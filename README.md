# ClickHouse 장애 해부학 — 로컬 장애 재현 및 실측 랩

『ClickHouse 장애 해부학』 본문에 수록된 R등급(실측) 데이터를 로컬 환경에서 직접 재현하고, 글로벌 실무 표준인 **2단계 옵저빌리티(외부 메트릭 경보 → SQL 드릴다운)**를 체험·검증하기 위한 공식 랩(Lab) 저장소입니다.

## 사전 요구사항
- Docker 및 Docker Compose v2
- Python 3.10+ (`pip install -r requirements.txt`)
- 최초 `--profile obs` 기동 시 인터넷 연결 (`grafana-clickhouse-datasource` 플러그인 자동 설치용)

## 프로파일 구성

| 프로파일 | 용도 | 기동 명령어 |
|---|---|---|
| `single` | 1~2부(MergeTree, `async_insert`, P1~P5 파트·병합·TTL·mutation, tmpfs inode 근사) | `docker compose --profile single up -d` |
| `replicated` | 3부(K1 읽기 전용 레플리카 242, K2 Keeper 포화, K3 DDL 큐 정체 + Toxiproxy 장애 주입) | `docker compose --profile replicated up -d` |
| `matrix` | 5부·부록 A(26.3 / 26.8 / 26.11 / 27.3 멀티 버전 순정 기본값·컬럼 자동 Diff) | `CH_VERSION=26.8 docker compose --profile matrix up -d` |
| `obs` | **2단계 옵저빌리티 스택** (VictoriaMetrics + vmalert + Grafana & ClickHouse 공식 플러그인) | `docker compose --profile single --profile obs up -d` |

> **참고**: `matrix` 프로파일은 순정 설정 기본값 실측의 무결성을 위해 `observability.xml`을 마운트하지 않습니다.

---

## 2단계 옵저빌리티 구성 (`--profile obs`)

글로벌 운영 현장에서 가장 보편적인 **"1단계: 외부 시계열 DB 메트릭·경보 → 2단계: ClickHouse 내부 시스템 테이블 SQL 드릴다운"** 루틴을 경량 3컨테이너(추가 RAM 약 350~450MB)로 구현했습니다.

```text
ClickHouse (:9363/metrics) ──(5초 스크래핑)──▶ VictoriaMetrics (:8428) ◀──▶ vmalert (:8880, alerts.yml)
                                                      │
                                                      ▼ (Datasource 1: PromQL/MetricsQL)
                                                   Grafana (:3000)
                                                      ▲ (Datasource 2: grafana-clickhouse-datasource)
ClickHouse (:8123 HTTP SQL) ──────────────────────────┘
```

### 접속 포트 및 기본 계정 (`.env` 기준)

| 서비스 | URL | 용도 |
|---|---|---|
| **Grafana** | http://localhost:3000 | 기본 계정 `admin` / `admin` — 2단계 통합 대시보드 자동 로드 |
| **VictoriaMetrics** | http://localhost:8428/vmui | 내장 VMUI — MetricsQL 탐색 및 스크래핑 타깃 확인 (`/targets`) |
| **vmalert** | http://localhost:8880 | 경보 룰(`configs/obs/alerts.yml`) 평가 및 `Firing` 상태 확인 (API: `/api/v1/rules`, `/api/v1/alerts`) |
| **ClickHouse Single** | http://localhost:8123 | HTTP SQL 인터페이스 (메트릭 엔드포인트는 내부 `:9363/metrics`) |

> **참고**: `--profile single --profile obs`로 단일 노드만 기동한 경우, VictoriaMetrics `/targets` 화면에서 복제 노드(`ch-replica-1/2:9363`)가 `down`으로 표시되는 것은 정상 동작이며 경보나 대시보드에 영향을 주지 않습니다.

### 사전 등록된 경보 룰 (`configs/obs/alerts.yml`)

| 경보명 | 조건식 (MetricsQL) | 심각도 | 대응 장·유형 |
|---|---|---|---|
| `ClickHousePartsApproachingDelayLimit` | `ClickHouseAsyncMetrics_MaxPartCountForPartition > 800` | warning | 1~3장 (P1) |
| `ClickHousePartsApproachingThrowLimit` | `ClickHouseAsyncMetrics_MaxPartCountForPartition > 2000` | critical | 1~3장 (P1, 코드 252 임박) |
| `ClickHouseInsertsDelayed` | `increase(ClickHouseProfileEvents_DelayedInserts[1m]) > 0` | warning | 1~3장 (P1) |
| `ClickHouseInsertsRejected` | `increase(ClickHouseProfileEvents_RejectedInserts[1m]) > 0` | critical | 1~3장 (P1) |
| `ClickHouseActiveMergesHigh` | `ClickHouseMetrics_Merge > 10` | warning | 3장·5장 (P2/P4) |
| `ClickHouseReadOnlyReplica` | `ClickHouseMetrics_ReadonlyReplica > 0` | critical | 6장 (K1, 코드 242) |
| `ClickHouseHighZooKeeperWait` | `rate(ClickHouseProfileEvents_ZooKeeperWaitMicroseconds[1m]) > 500000` | warning | 7장 (K2) |

### 2단계 진단 워크플로 (Grafana 기본 대시보드)
1. **1단계 (상단 패널 — VictoriaMetrics)**: `MaxPartCountForPartition`, `DelayedInserts`/`RejectedInserts`, `Merge`/`ReadonlyReplica` 시계열 추이와 `ALERTS{alertstate="firing"}` 표에서 이상 징후와 경보 발화를 즉시 감지합니다.
2. **2단계 (하단 패널 — ClickHouse 공식 플러그인)**: 경보가 발화하면 동일 화면 하단의 1.6절 점검 SQL 패널(`system.parts` 파티션별 Top 20, `system.merges` 진행 중 병합, `system.part_log` 실패 이벤트)에서 문제 테이블·`partition_id`·`part_name`을 즉시 특정합니다.

---

## 빠른 시작

```bash
cp .env.example .env

# 1) 단일 노드만 경량 기동 (자동 실측 스크립트 실행용)
docker compose --profile single up -d

# 2) 단일 노드 + 2단계 옵저빌리티 스택 함께 기동
docker compose --profile single --profile obs up -d

# 3) 복제 클러스터 + 2단계 옵저빌리티 스택 함께 기동
docker compose --profile replicated --profile obs up -d

# 종료 및 볼륨 초기화
docker compose --profile single --profile replicated --profile obs down -v
```

## 산출물 구조 (Evidence Bundle)

모든 시나리오는 `results/<CH_VERSION>/<장_시나리오>/` 하위에 아래 4종을 자동 생성합니다.
- `meta.json`: 실제 `SELECT version()`, Docker 이미지 다이제스트, 실행 일시
- `raw/*.csv`: `system.*` 테이블 원본 덤프
- `charts/*.png`: ClickHouse 내장 `system.metric_log` / `part_log` 기반 300 DPI 출판용 차트
- `summary.md`: 기획안 §4.5 산출물 10필드 요약 및 원고 삽입용 Markdown 표
