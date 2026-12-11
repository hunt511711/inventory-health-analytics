import os
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from inventory.policy import abc, health, recommend, xyz  # noqa: E402
from inventory.simulate import simulate  # noqa: E402


def test_simulation_orders_and_receives_after_lead_time():
    demand = np.array([[5.0, 5.0, 5.0, 5.0, 5.0]])
    out = simulate(demand, rop=np.array([10.0]), order_qty=np.array([20.0]), lead_time=np.array([2]),
                   start_on_hand=np.array([15.0]))
    # week 1: 15 - 5 = 10 <= 10, order 20 due in week 3
    assert out["on_hand"][0].tolist() == [10, 5, 20, 15, 10]
    assert out["receipts"][0].tolist() == [0, 0, 20, 0, 0]
    assert out["lost"].sum() == 0


def test_simulation_loses_sales_when_empty():
    out = simulate(np.array([[8.0, 8.0]]), np.array([0.0]), np.array([1.0]), np.array([3]), np.array([5.0]))
    assert out["shipped"][0].tolist() == [5, 0]
    assert out["lost"][0].tolist() == [3, 8]


def test_abc_split():
    v = pd.Series([50, 30, 10, 5, 3, 2], index=list("abcdef"))
    assert abc(v).tolist() == ["A", "A", "B", "B", "C", "C"]


def test_xyz_thresholds():
    assert xyz(pd.Series([0.2, 0.7, 1.5])).tolist() == ["X", "Y", "Z"]


def test_recommended_policy():
    s = pd.DataFrame({"mean_demand": [10.0], "sd_demand": [4.0], "lead_time_weeks": [4], "abc": ["B"]})
    r = recommend(s).iloc[0]
    assert r.rec_safety_stock == np.ceil(1.65 * 4 * 2)   # 14
    assert r.rec_rop == 40 + 14
    assert r.rec_order_qty == 40


def test_health_buckets():
    assert health(100, 30, 10, 50) == "Dead"
    assert health(0, 0, 10, 50) == "Out of stock"
    assert health(5, 0, 10, 50) == "At risk"
    assert health(80, 0, 10, 50) == "Excess"
    assert health(30, 0, 10, 50) == "Healthy"


def test_sql_abc_matches_python():
    os.chdir(ROOT)
    py = pd.read_csv(ROOT / "output/item_dc_health.csv").groupby(["dc_code", "abc"]).size()
    sql = (ROOT / "sql/inventory_health.sql").read_text().split("-- Q2")[0]
    sql = "\n".join(l for l in sql.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
    df = duckdb.connect().execute(sql).df().set_index(["dc_code", "abc"]).item_dcs
    assert (df.sort_index() == py.sort_index()).all()
