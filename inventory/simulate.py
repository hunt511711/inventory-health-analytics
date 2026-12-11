"""Weekly inventory simulation for a reorder-point policy with lost sales.

Every item-DC series is simulated at once with numpy, one week at a time.
"""
from __future__ import annotations

import numpy as np


def simulate(demand: np.ndarray, rop: np.ndarray, order_qty: np.ndarray, lead_time: np.ndarray,
             start_on_hand: np.ndarray) -> dict[str, np.ndarray]:
    """Simulate a continuous-review (s, Q) policy reviewed weekly.

    demand:      (series, weeks) units demanded
    rop:         (series,) reorder point on inventory position
    order_qty:   (series,) order quantity
    lead_time:   (series,) whole weeks from order to receipt (>= 1)
    Returns arrays of shape (series, weeks): shipped, lost, on_hand (end of week), receipts, on_order.
    """
    n, weeks = demand.shape
    max_lt = int(lead_time.max())
    pipeline = np.zeros((n, weeks + max_lt + 1))
    on_hand = start_on_hand.astype(float).copy()
    out = {k: np.zeros((n, weeks)) for k in ("shipped", "lost", "on_hand", "receipts", "on_order")}
    rows = np.arange(n)
    for t in range(weeks):
        receipts = pipeline[:, t]
        on_hand += receipts
        shipped = np.minimum(on_hand, demand[:, t])
        on_hand -= shipped
        on_order = pipeline[:, t + 1:].sum(axis=1)
        position = on_hand + on_order
        # order enough multiples of Q to lift the position above the reorder point
        n_orders = np.where(position <= rop, np.ceil((rop - position + 1) / np.maximum(order_qty, 1)), 0)
        qty = n_orders * order_qty
        pipeline[rows, t + lead_time] += qty
        out["shipped"][:, t] = shipped
        out["lost"][:, t] = demand[:, t] - shipped
        out["on_hand"][:, t] = on_hand
        out["receipts"][:, t] = receipts
        out["on_order"][:, t] = on_order + qty
    return out
