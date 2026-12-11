"""Classification and recommended stocking policy."""
from __future__ import annotations

import numpy as np
import pandas as pd

SERVICE_Z = {"A": 2.05, "B": 1.65, "C": 1.28}        # 98%, 95%, 90% cycle service
CYCLE_WEEKS = {"A": 2, "B": 4, "C": 8}               # order quantity in weeks of mean demand


def abc(value: pd.Series, a: float = 0.80, b: float = 0.95) -> pd.Series:
    """A = items making the first 80% of value, B = the next 15%, C = the rest."""
    order = value.sort_values(ascending=False)
    share = order.cumsum() / order.sum()
    prev = share.shift(fill_value=0)
    cls = np.where(prev < a, "A", np.where(prev < b, "B", "C"))
    return pd.Series(cls, index=order.index).reindex(value.index)


def xyz(cv: pd.Series) -> pd.Series:
    """Demand variability: X steady (CV < 0.5), Y variable (< 1.0), Z erratic."""
    return pd.Series(np.where(cv < 0.5, "X", np.where(cv < 1.0, "Y", "Z")), index=cv.index)


def recommend(stats: pd.DataFrame) -> pd.DataFrame:
    """stats needs mean_demand, sd_demand, lead_time_weeks, abc. Adds safety stock, ROP, order qty, max."""
    z = stats.abc.map(SERVICE_Z)
    out = stats.copy()
    out["rec_safety_stock"] = np.ceil(z * stats.sd_demand * np.sqrt(stats.lead_time_weeks))
    out["rec_rop"] = np.ceil(stats.mean_demand * stats.lead_time_weeks) + out.rec_safety_stock
    out["rec_order_qty"] = np.maximum(1, np.ceil(stats.mean_demand * stats.abc.map(CYCLE_WEEKS)))
    out["rec_max"] = out.rec_safety_stock + out.rec_order_qty
    return out


def health(on_hand: float, weeks_since_demand: int, safety_stock: float, max_level: float) -> str:
    if weeks_since_demand >= 26 and on_hand > 0:
        return "Dead"
    if on_hand <= 0:
        return "Out of stock"
    if on_hand < safety_stock:
        return "At risk"
    if on_hand > max_level * 1.5:
        return "Excess"
    return "Healthy"
