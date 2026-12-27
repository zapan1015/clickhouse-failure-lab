"""원고 직결형 R등급 증거 패키지(Evidence Bundle) 생성 유틸리티."""

from __future__ import annotations

import csv
import datetime as dt
import json
import platform
import subprocess
from pathlib import Path
from typing import Any


def _docker_image_digest(container_name: str) -> str:
    try:
        out = subprocess.check_output(
            ["docker", "inspect", "--format", "{{.Image}}", container_name],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return out
    except Exception:
        return "unknown"


class EvidenceBundle:
    """results/<version_tag>/<scenario_id>/ 하위에 meta.json, raw/, charts/, summary.md를 관리합니다."""

    def __init__(self, lab_root: Path, version_tag: str, scenario_id: str) -> None:
        self.root = lab_root / "results" / version_tag / scenario_id
        self.raw_dir = self.root / "raw"
        self.charts_dir = self.root / "charts"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.charts_dir.mkdir(parents=True, exist_ok=True)

    def write_meta(
        self,
        scenario_id: str,
        ch_version_full: str,
        container_name: str,
        extra: dict[str, Any] | None = None,
    ) -> Path:
        meta = {
            "scenario_id": scenario_id,
            "executed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "clickhouse_version": ch_version_full,
            "docker_image_id": _docker_image_digest(container_name),
            "host_platform": platform.platform(),
        }
        if extra:
            meta.update(extra)
        path = self.root / "meta.json"
        path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def write_csv(self, filename: str, headers: list[str], rows: list[list[str]]) -> Path:
        path = self.raw_dir / filename
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)
        return path

    def write_summary(
        self,
        title: str,
        item: str,
        fact: str,
        target_version: str,
        script_name: str,
        tables_markdown: str = "",
        notes: str = "",
    ) -> Path:
        today = dt.date.today().isoformat()
        content = f"""# {title}

## 기획안 §4.5 표준 산출물 요약
- **항목**: {item}
- **사실(수치·정의)**: {fact}
- **출처 URL / 문서명 / 최종 수정일**: 로컬 재현 실측 (`{script_name}`)
- **근거 등급**: R (로컬 실측)
- **대상 버전**: {target_version}
- **운영 형태**: 자체 운영 (Docker 공식 이미지)
- **충돌하는 자료**: 없음 (해당 시 본문 주석 참조)
- **확인 일자**: {today}
- **상태**: 확정
- **실측 스크립트**: `scenarios/{script_name}`

---

## 실측 결과 표

{tables_markdown}

{notes}
"""
        path = self.root / "summary.md"
        path.write_text(content.strip() + "\n", encoding="utf-8")
        return path


def to_markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    if not headers:
        return ""
    lines = [
        "| " + " | ".join(str(h) for h in headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(c).replace("\n", " ") for c in r) + " |")
    return "\n".join(lines)
