"""Charts for the README. Run after run_analysis.py."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BLUE, ORANGE, RED, INK, INK2, GRID, GRAY = "#257de0", "#f47230", "#ec4647", "#191919", "#666666", "#e6e6e6", "#9c9c9c"
ROOT = Path(__file__).resolve().parents[1]
OUT, IMG = ROOT / "output", ROOT / "images"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True})


def health_chart() -> None:
    hb = pd.read_csv(OUT / "health_buckets.csv", index_col=0)
    hb = hb[hb.on_hand_value > 0]
    colors = {"Healthy": GRAY, "Excess": ORANGE, "Dead": RED, "At risk": BLUE}
    fig, ax = plt.subplots(figsize=(8, 3.2))
    y = np.arange(len(hb))[::-1]
    ax.barh(y, hb.on_hand_value / 1e6, color=[colors[h] for h in hb.index], height=0.55)
    for yi, (name, r) in zip(y, hb.iterrows()):
        note = f"${r.on_hand_value / 1e6:.1f}M  ({int(r.item_dcs):,} item-DCs)"
        ax.text(r.on_hand_value / 1e6 + 0.1, yi, note, va="center", color=INK)
    ax.set_yticks(y, hb.index)
    ax.set_xlabel("On-hand value at year end ($M)")
    ax.set_xlim(0, hb.on_hand_value.max() / 1e6 * 1.45)
    ax.grid(axis="y", visible=False)
    total = hb.loc[["Excess", "Dead"], "excess_value"].sum()
    ax.set_title(f"${total / 1e6:.1f}M of year-end stock is excess or dead", loc="left", color=INK)
    fig.tight_layout()
    fig.savefig(IMG / "health_buckets.png", dpi=150)
    plt.close(fig)


def matrix_chart() -> None:
    m = pd.read_csv(OUT / "abc_xyz_inventory_value.csv", index_col=0) / 1e6
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    ax.imshow(m.values, cmap="Blues", vmin=0, vmax=m.values.max() * 1.15)
    labels = {"X": "X steady", "Y": "Y variable", "Z": "Z erratic"}
    ax.set_xticks(range(3), [labels[c] for c in m.columns])
    ax.set_yticks(range(3), [f"{r} items" for r in m.index])
    ax.grid(False)
    for i in range(3):
        for j in range(3):
            v = m.values[i, j]
            ax.text(j, i, f"${v:.1f}M", ha="center", va="center", color="white" if v > m.values.max() * 0.55 else INK)
    ax.set_title("Average inventory value by ABC and XYZ", loc="left", color=INK)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    fig.savefig(IMG / "abc_xyz_matrix.png", dpi=150)
    plt.close(fig)


def whatif_chart() -> None:
    w = pd.read_csv(OUT / "what_if_weekly.csv", parse_dates=["week_start"])
    wi = pd.read_csv(OUT / "what_if.csv")
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.plot(w.week_start, w.current_inventory_value / 1e6, color=GRAY, lw=2,
            label=f"Current settings: {wi.unit_fill_rate[0]:.1%} fill rate")
    ax.plot(w.week_start, w.recommended_inventory_value / 1e6, color=BLUE, lw=2,
            label=f"Recommended settings: {wi.unit_fill_rate[1]:.1%} fill rate")
    ax.set_ylabel("Inventory on hand ($M)")
    ax.set_ylim(0, None)
    cut = 1 - wi.avg_inventory_value[1] / wi.avg_inventory_value[0]
    ax.set_title(f"Same demand, {cut:.0%} less inventory and a higher fill rate", loc="left", color=INK)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    fig.tight_layout()
    fig.savefig(IMG / "what_if_inventory.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    IMG.mkdir(exist_ok=True)
    health_chart(); matrix_chart(); whatif_chart()
    print("charts written")
