# 2단계 스팟(Spot) 정밀 검증 랩 안내

본 디렉터리는 1단계 Docker Compose 랩으로 근사하기 어려운 커널·스토리지·쿠버네티스(Kubernetes) 의존 장애를 저자 검증용으로 정밀 실측하기 위한 공간입니다.

- `ch08_cgroup_oom_and_ext4/` (4부 8장 투입 예정)
  - WSL2 Ubuntu 네이티브 `systemd` + cgroup v2 (`MemoryOOMGroup=0` vs `1`) 기반 OOM 카나리 무력화 및 `dmesg` 채집
  - `dd` + `mkfs.ext4 -N` 기반 실제 ext4 loopback 아이노드(inode) 고갈 재현
  - 커널 옵션 부족 시 Hyper-V 기반 경량 Linux VM으로 폴백 (VirtualBox 미사용)
- `ch10_k8s_altinity_operator/` (4부 10장 투입 예정)
  - `kind` 또는 `k3d` + Altinity ClickHouse Operator 기반 국내 K8s 자체 구축 운영 패턴 실측
