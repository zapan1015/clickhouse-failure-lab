# ClickHouse 장애 해부학 — 로컬 장애 재현 및 실측 랩

『ClickHouse 장애 해부학』 본문에 수록된 R등급(실측) 데이터를 로컬 환경에서 직접 재현하고 검증하기 위한 공식 랩(Lab) 저장소입니다.

## 사전 요구사항
- Docker 및 Docker Compose v2
- Python 3.10+ (`pip install -r requirements.txt`)

## 프로파일 구성

| 프로파일 | 용도 | 기동 명령어 |
|---|---|---|
| `single` | 1~2부(MergeTree, `async_insert`, P1~P5 파트·병합·TTL·mutation, tmpfs inode 근사) | `docker compose --profile single up -d` |
| `replicated` | 3부(K1 읽기 전용 레플리카 242, K2 Keeper 포화, K3 DDL 큐 정체 + Toxiproxy 장애 주입) | `docker compose --profile replicated up -d` |
| `matrix` | 5부·부록 A(26.3 / 26.8 / 26.11 / 27.3 멀티 버전 기본값·컬럼 자동 Diff) | `CH_VERSION=26.8 docker compose --profile matrix up -d` |

## 빠른 시작

```bash
cp .env.example .env
docker compose --profile single up -d
# 종료 및 볼륨 초기화
docker compose --profile single down -v
```

## 산출물 구조 (Evidence Bundle)

모든 시나리오는 `results/<CH_VERSION>/<장_시나리오>/` 하위에 아래 4종을 자동 생성합니다.
- `meta.json`: 실제 `SELECT version()`, Docker 이미지 다이제스트, 실행 일시
- `raw/*.csv`: `system.*` 테이블 원본 덤프
- `charts/*.png`: ClickHouse 내장 `system.metric_log` / `part_log` 기반 300 DPI 출판용 차트
- `summary.md`: 기획안 §4.5 산출물 10필드 요약 및 원고 삽입용 Markdown 표
