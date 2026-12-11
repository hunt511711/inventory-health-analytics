"""Classify every item-DC, score inventory health, recommend new settings and test them in simulation.

    python analysis/run_analysis.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from inventory.policy import abc, health, recommend, xyz  # noqa: E402
from inventory.simulate import simulate  # noqa: E402

DATA, OUT, DOCS = ROOT / "data", ROOT / "output", ROOT / "docs"


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    f = pd.read_csv(DATA / "inventory_weekly.csv.gz")
    items = pd.read_csv(DATA / "items.csv")
    return f, items


def item_stats(f: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    g = f.groupby(["dc_code", "item_id"])
    s = g.agg(annual_demand=("demand_units", "sum"), annual_shipped=("shipped_units", "sum"),
              mean_demand=("demand_units", "mean"), sd_demand=("demand_units", "std"),
              avg_on_hand=("on_hand_units", "mean")).reset_index()
    last = f[f.fiscal_week == f.fiscal_week.max()][["dc_code", "item_id", "on_hand_units"]]
    active = f[f.demand_units > 0].groupby(["dc_code", "item_id"]).fiscal_week.max().rename("last_demand_week")
    s = s.merge(last, on=["dc_code", "item_id"]).merge(active, on=["dc_code", "item_id"], how="left")
    s["weeks_since_demand"] = f.fiscal_week.max() - s.last_demand_week.fillna(0)
    s = s.merge(items, on="item_id")
    s["cogs"] = s.annual_shipped * s.unit_cost
    s["lost_sales_cost"] = (s.annual_demand - s.annual_shipped) * s.unit_cost
    s["on_hand_value"] = s.on_hand_units * s.unit_cost
    s["avg_inventory_value"] = s.avg_on_hand * s.unit_cost
    s["fill_rate"] = np.where(s.annual_demand > 0, s.annual_shipped / s.annual_demand, 1.0)
    s["cv"] = np.where(s.mean_demand > 0, s.sd_demand / s.mean_demand, 9.9)
    s["weeks_of_supply"] = np.where(s.mean_demand > 0, s.on_hand_units / s.mean_demand, np.inf)
    # classify within each DC: a DC's A items are the ones that move its own dollars
    s["abc"] = s.groupby("dc_code", group_keys=False).cogs.apply(abc)
    s["xyz"] = xyz(s.cv)
    return s


def main() -> None:
    OUT.mkdir(exist_ok=True)
    f, items = load()
    s = recommend(item_stats(f, items))
    s["health"] = [health(o, w, ss, mx) for o, w, ss, mx in
                   zip(s.on_hand_units, s.weeks_since_demand, s.rec_safety_stock, s.rec_max)]
    s["excess_units"] = np.where(s.health == "Dead", s.on_hand_units,
                                 np.where(s.health == "Excess", s.on_hand_units - s.rec_max, 0))
    s["excess_value"] = s.excess_units * s.unit_cost

    # What-if: replay the same year of demand with the recommended settings
    f = f.sort_values(["dc_code", "item_id", "fiscal_week"])
    keys = f[["dc_code", "item_id"]].drop_duplicates().reset_index(drop=True)
    demand = f.demand_units.to_numpy().reshape(len(keys), -1).astype(float)
    pol = keys.merge(s, on=["dc_code", "item_id"])
    opening = keys.merge(pd.read_csv(DATA / "opening_on_hand.csv"), on=["dc_code", "item_id"])
    rec_start = (pol.rec_rop + pol.rec_order_qty / 2).to_numpy()
    sim = simulate(demand, pol.rec_rop.to_numpy(), pol.rec_order_qty.to_numpy(),
                   pol.lead_time_weeks.to_numpy(), np.round(rec_start))
    cost = pol.unit_cost.to_numpy()[:, None]
    current_inv = (f.on_hand_units.to_numpy().reshape(len(keys), -1) * cost).sum(axis=0).mean()
    rec_inv = (sim["on_hand"] * cost).sum(axis=0).mean()
    current_fill = s.annual_shipped.sum() / s.annual_demand.sum()
    rec_fill = sim["shipped"].sum() / demand.sum()
    cogs = s.cogs.sum()

    s.round(3).to_csv(OUT / "item_dc_health.csv", index=False)
    whatif = pd.DataFrame({
        "policy": ["Current settings", "Recommended settings"],
        "avg_inventory_value": [round(current_inv), round(rec_inv)],
        "unit_fill_rate": [round(current_fill, 4), round(rec_fill, 4)],
        "turns": [round(cogs / current_inv, 2), round((sim["shipped"] * cost).sum() / rec_inv, 2)],
    })
    whatif.to_csv(OUT / "what_if.csv", index=False)
    weeks = sorted(f.week_start.unique())
    pd.DataFrame({"week_start": weeks,
                  "current_inventory_value": (f.on_hand_units.to_numpy().reshape(len(keys), -1) * cost).sum(axis=0).round(0),
                  "recommended_inventory_value": (sim["on_hand"] * cost).sum(axis=0).round(0)}).to_csv(
        OUT / "what_if_weekly.csv", index=False)

    matrix = s.pivot_table(index="abc", columns="xyz", values="avg_inventory_value", aggfunc="sum").round(0)
    counts = s.pivot_table(index="abc", columns="xyz", values="item_id", aggfunc="count")
    hb = s.groupby("health").agg(item_dcs=("item_id", "count"), on_hand_value=("on_hand_value", "sum"),
                                 excess_value=("excess_value", "sum")).reindex(
        ["Healthy", "Excess", "Dead", "At risk", "Out of stock"]).fillna(0)
    dc = s.groupby("dc_code").agg(on_hand_value=("on_hand_value", "sum"), excess_value=("excess_value", "sum"),
                                  cogs=("cogs", "sum"), avg_inv=("avg_inventory_value", "sum"),
                                  lost_sales_cost=("lost_sales_cost", "sum"))
    dc["turns"] = dc.cogs / dc.avg_inv
    dc["excess_share"] = dc.excess_value / dc.on_hand_value
    dc.to_csv(OUT / "dc_summary.csv")
    hb.to_csv(OUT / "health_buckets.csv")
    matrix.to_csv(OUT / "abc_xyz_inventory_value.csv")

    released = current_inv - rec_inv
    md = [
        "# Inventory health results (synthetic data)", "",
        f"800 items × 6 DCs = {len(s):,} item-DC combinations, 52 weeks of FY26.", "",
        "## Where the money sits", "",
        f"- On hand at year end: **${s.on_hand_value.sum():,.0f}**. Excess and dead stock: **${s.excess_value.sum():,.0f}** "
        f"({s.excess_value.sum() / s.on_hand_value.sum():.0%}).",
        f"- Lost sales at cost over the year: **${s.lost_sales_cost.sum():,.0f}**, "
        f"{(s.lost_sales_cost[s.abc == 'A'].sum() / s.lost_sales_cost.sum()):.0%} of it on A items.", "",
        "### Health buckets at year end", "", hb.round(0).to_markdown(floatfmt=",.0f"), "",
        "### Average inventory value by ABC (value) and XYZ (variability)", "", matrix.to_markdown(floatfmt=",.0f"), "",
        "Item-DC counts:", "", counts.to_markdown(), "",
        "## What-if: same demand, recommended settings", "",
        whatif.assign(avg_inventory_value=whatif.avg_inventory_value.map("${:,.0f}".format), unit_fill_rate=whatif.unit_fill_rate.map("{:.1%}".format)).to_markdown(index=False), "",
        f"Recommended settings carry **${released:,.0f} less inventory on average ({released / current_inv:.0%})** "
        f"and lift unit fill rate from {current_fill:.1%} to {rec_fill:.1%}. "
        "The simulation starts from recommended levels, so it shows the steady state, not the months of selling down the excess.", "",
        "## By DC", "", dc.assign(**{c: dc[c].map("${:,.0f}".format) for c in
                                      ["on_hand_value", "excess_value", "cogs", "avg_inv", "lost_sales_cost"]},
                                   turns=dc.turns.map("{:.1f}".format),
                                   excess_share=dc.excess_share.map("{:.0%}".format)).to_markdown(), "",
    ]
    (DOCS / "results.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
