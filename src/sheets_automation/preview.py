"""Render a PNG chart used in the README and docs."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def render_monthly_chart(
    monthly: pd.DataFrame,
    output_path: Path | str,
    *,
    title: str,
    currency_symbol: str,
) -> Path:
    """Save a bar chart of monthly revenue."""

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    figure, axis = plt.subplots(figsize=(10, 5.2), dpi=140)
    figure.patch.set_facecolor("#F7F5F1")
    axis.set_facecolor("#F7F5F1")
    months = monthly["month"].tolist()
    values = monthly["revenue"].tolist()
    bars = axis.bar(months, values, color="#1F6F8B", width=0.62)
    axis.set_title(title, loc="left", fontsize=14, color="#1B365D", pad=12, fontweight="bold")
    axis.set_ylabel(f"Revenue, {currency_symbol}", color="#334155")
    axis.tick_params(colors="#334155")
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.spines["left"].set_color("#D0D7E2")
    axis.spines["bottom"].set_color("#D0D7E2")
    axis.yaxis.grid(True, linestyle="--", linewidth=0.6, color="#D0D7E2")
    axis.set_axisbelow(True)
    for bar, value in zip(bars, values, strict=True):
        axis.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{currency_symbol}{value:,.0f}",
            ha="center",
            va="bottom",
            fontsize=8,
            color="#1B365D",
        )
    figure.tight_layout()
    figure.savefig(path, bbox_inches="tight")
    plt.close(figure)
    return path
