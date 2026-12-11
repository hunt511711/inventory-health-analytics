"""Generate a year of weekly item-level inventory for six fictional DCs.

Planners' current settings are deliberately uneven: some items carry far too much
safety stock, some too little, and a few products are fading out. All numbers are
synthetic and seeded.

    python generator/generate_data.py
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from inventory.simulate import simulate  # noqa: E402

SEED = 2718
OUT = ROOT / "data"
WEEKS = 52
FIRST_WEEK = date(2025, 6, 29)  # FY26 week 1, a Sunday
DCS = {"DC01": ("Riverton", 1.35), "DC02": ("Maple Falls", 1.00), "DC03": ("Copper Ridge", 0.85),
       "DC04": ("Harbor Point", 1.15), "DC05": ("Prairie Glen", 0.70), "DC06": ("Sunmesa", 0.80)}
CATEGORIES = {  # name: (unit cost range, share of items)
    "Fasteners": ((0.8, 6), 0.16), "Hand Tools": ((6, 45), 0.14), "Power Tools": ((40, 260), 0.08),
    "Plumbing": ((3, 60), 0.14), "Electrical": ((2, 55), 0.14), "Paint & Sundries": ((4, 40), 0.12),
    "Lawn & Garden": ((5, 90), 0.12), "Seasonal": ((8, 120), 0.10),
}
N_ITEMS = 800


def main() -> None:
    rng = np.random.default_rng(SEED)
    OUT.mkdir(exist_ok=True)
    cats = rng.choice(list(CATEGORIES), size=N_ITEMS, p=[v[1] for v in CATEGORIES.values()])
    cost = np.array([np.round(np.exp(rng.uniform(*np.log(CATEGORIES[c][0]))), 2) for c in cats])
    items = pd.DataFrame({
        "item_id": [f"I{i:05d}" for i in range(1, N_ITEMS + 1)],
        "category": cats,
        "unit_cost": cost,
        "vendor_id": [f"V{v:03d}" for v in rng.integers(1, 61, N_ITEMS)],
        "lead_time_weeks": rng.choice([1, 2, 3, 4, 5, 6], size=N_ITEMS, p=[0.12, 0.28, 0.25, 0.18, 0.10, 0.07]),
        # demand pattern drives how the item behaves
        "pattern": rng.choice(["smooth", "erratic", "intermittent", "fading"], size=N_ITEMS, p=[0.48, 0.24, 0.20, 0.08]),
    })
    # cheaper items sell more units
    base_rate = np.exp(rng.normal(np.log(9), 1.0, N_ITEMS)) * (10 / np.sqrt(items.unit_cost.clip(lower=1)))
    items.to_csv(OUT / "items.csv", index=False, columns=["item_id", "category", "unit_cost", "vendor_id", "lead_time_weeks"])
    pd.DataFrame([{"dc_code": k, "dc_name": f"{k} {v[0]}"} for k, v in DCS.items()]).to_csv(OUT / "dcs.csv", index=False)

    weeks = np.arange(WEEKS)
    season = 1 + 0.25 * np.exp(-((weeks - 44) / 6) ** 2)
    series, demand = [], []
    for dc, (_, size) in DCS.items():
        for i, it in items.iterrows():
            mu = base_rate[i] * size * rng.uniform(0.7, 1.3)
            seas = season if it.category in ("Lawn & Garden", "Seasonal") else np.ones(WEEKS)
            if it.pattern == "smooth":
                d = rng.poisson(mu * seas)
            elif it.pattern == "erratic":
                d = rng.negative_binomial(1.2, 1.2 / (1.2 + mu * seas))
            elif it.pattern == "intermittent":
                d = (rng.random(WEEKS) < 0.18) * rng.poisson(mu * 4, WEEKS)
            else:  # fading: demand stops partway through the year
                stop = rng.integers(8, 26)
                d = np.where(weeks < stop, rng.poisson(mu * np.linspace(1, 0.2, WEEKS)), 0)
            series.append((dc, it.item_id, it.lead_time_weeks, it.pattern))
            demand.append(d)
    demand = np.array(demand, dtype=float)
    meta = pd.DataFrame(series, columns=["dc_code", "item_id", "lead_time_weeks", "pattern"])
    n = len(meta)

    # Planners' current settings, based on last year's average with uneven judgement
    prior_mean = demand[:, :13].mean(axis=1) * rng.uniform(0.8, 1.2, n) + 0.05
    prior_sd = np.maximum(demand[:, :13].std(axis=1), 0.5)
    ss_mult = rng.choice([0.4, 1.0, 1.6, 3.0], size=n, p=[0.18, 0.40, 0.27, 0.15])
    lt = meta.lead_time_weeks.to_numpy()
    rop = np.ceil(prior_mean * lt + 1.65 * prior_sd * np.sqrt(lt) * ss_mult)
    order_qty = np.maximum(1, np.ceil(prior_mean * rng.choice([2, 4, 6, 10], size=n, p=[0.2, 0.35, 0.3, 0.15])))
    start = rop + order_qty * rng.uniform(0.3, 1.2, n)
    # fading items were bought heavily before demand dropped
    fading = meta.pattern.eq("fading").to_numpy()
    start[fading] *= 2.5

    sim = simulate(demand, rop, order_qty, lt, np.round(start))
    settings = meta[["dc_code", "item_id"]].assign(current_rop=rop.astype(int), current_order_qty=order_qty.astype(int))
    settings.to_csv(OUT / "current_settings.csv", index=False)
    pd.DataFrame({"dc_code": meta.dc_code, "item_id": meta.item_id,
                  "start_on_hand": np.round(start).astype(int)}).to_csv(OUT / "opening_on_hand.csv", index=False)

    week_start = [(FIRST_WEEK + timedelta(weeks=int(w))).isoformat() for w in weeks]
    fact = pd.DataFrame({
        "week_start": np.tile(week_start, n),
        "fiscal_week": np.tile(weeks + 1, n),
        "dc_code": np.repeat(meta.dc_code.to_numpy(), WEEKS),
        "item_id": np.repeat(meta.item_id.to_numpy(), WEEKS),
        "demand_units": demand.ravel().astype(int),
        "shipped_units": sim["shipped"].ravel().astype(int),
        "receipts_units": sim["receipts"].ravel().astype(int),
        "on_hand_units": sim["on_hand"].ravel().astype(int),
        "on_order_units": sim["on_order"].ravel().astype(int),
    })
    fact.to_csv(OUT / "inventory_weekly.csv.gz", index=False, compression="gzip")
    print(f"{len(items):,} items, {n:,} item-DC series, {len(fact):,} weekly rows")


if __name__ == "__main__":
    main()
