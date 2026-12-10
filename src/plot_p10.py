"""Bar charts of P@10 and nDCG@10 per information need, for the setups compared on the slides.

Input:  eval/results/metrics.csv  (src/evaluate.py)
Output: report/figures/p10_ndcg_per_need.{pdf,png}

Usage:  python src/plot_p10.py              # S0 vs S1
        python src/plot_p10.py S0 S1 S2
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COLORS = ["#2a78d6", "#eb6834", "#1baf7a"]   # fixed categorical order: setup 1, 2, 3
INK, MUTED, GRID = "#2b2b29", "#6b6b66", "#e4e4e0"


def main():
    setups = sys.argv[1:] or ["S0", "S1"]
    table = pd.read_csv(ROOT / "eval" / "results" / "metrics.csv")
    table = table[table["setup"].isin(setups)]
    needs = sorted(table["need"].unique())

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
    width = 0.8 / len(setups)
    for ax, measure in zip(axes, ["P@10", "nDCG@10"]):
        pivot = table.pivot(index="need", columns="setup", values=measure).loc[needs]
        for i, setup in enumerate(setups):
            xs = [n + (i - (len(setups) - 1) / 2) * width for n in range(len(needs))]
            ax.bar(xs, pivot[setup], width=width - 0.03, color=COLORS[i], label=setup)
        means = "   ".join(f"{s} mean {pivot[s].mean():.2f}" for s in setups)
        ax.set_title(f"{measure}   ({means})", color=INK, fontsize=11, loc="left")
        ax.set_xticks(range(len(needs)), needs)
        ax.set_ylim(0, 1.05)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ["top", "right", "left"]:
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(MUTED)
        ax.tick_params(colors=MUTED, length=0)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=10, loc="upper center", ncol=len(setups), labelcolor=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    out = ROOT / "report" / "figures" / "p10_ndcg_per_need"
    fig.savefig(f"{out}.pdf")
    fig.savefig(f"{out}.png", dpi=200)
    print(f"Wrote {out.relative_to(ROOT)}.pdf/.png for {', '.join(setups)}")


if __name__ == "__main__":
    main()
