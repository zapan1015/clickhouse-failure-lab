"""ClickHouse 내장 system.* 로그 기반 300 DPI 출판용 차트 생성기."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence


def save_timeseries_chart(
    output_path: Path,
    title: str,
    x_labels: Sequence[str],
    series: dict[str, Sequence[float]],
    y_label: str,
    x_label: str = "Elapsed / Time",
) -> Path:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError(
            "matplotlib가 설치되지 않았습니다. `pip install -r requirements.txt` 실행 후 다시 시도해 주세요."
        ) from exc

    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(8.0, 4.2), dpi=300)
    for label, values in series.items():
        ax.plot(x_labels, values, marker="o", markersize=3, linewidth=1.6, label=label)

    ax.set_title(title, fontsize=12, fontweight="bold", pad=10)
    ax.set_xlabel(x_label, fontsize=10)
    ax.set_ylabel(y_label, fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(frameon=True, fontsize=9)
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    return output_path
