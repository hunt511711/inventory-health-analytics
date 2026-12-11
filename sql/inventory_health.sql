-- Inventory health queries. Written for DuckDB reading the CSVs directly; the same logic ports to
-- T-SQL or Spark SQL by swapping read_csv_auto for a table name.

-- Q1: ABC class per DC by cost of goods shipped (A = first 80% of value, B = next 15%, C = rest)
WITH item_value AS (
    SELECT f.dc_code, f.item_id, SUM(f.shipped_units * i.unit_cost) AS cogs
    FROM read_csv_auto('data/inventory_weekly.csv.gz') f
    JOIN read_csv_auto('data/items.csv') i USING (item_id)
    GROUP BY 1, 2
), ranked AS (
    SELECT *,
           SUM(cogs) OVER (PARTITION BY dc_code ORDER BY cogs DESC ROWS UNBOUNDED PRECEDING) - cogs AS value_before,
           SUM(cogs) OVER (PARTITION BY dc_code) AS dc_total
    FROM item_value
)
SELECT dc_code,
       CASE WHEN value_before < 0.80 * dc_total THEN 'A'
            WHEN value_before < 0.95 * dc_total THEN 'B' ELSE 'C' END AS abc,
       COUNT(*) AS item_dcs,
       ROUND(SUM(cogs)) AS cogs
FROM ranked
GROUP BY 1, 2
ORDER BY 1, 2;

-- Q2: weeks of supply at year end, bucketed
WITH last_week AS (
    SELECT dc_code, item_id, on_hand_units
    FROM read_csv_auto('data/inventory_weekly.csv.gz')
    WHERE fiscal_week = 52
), avg_demand AS (
    SELECT dc_code, item_id, AVG(demand_units) AS weekly_demand
    FROM read_csv_auto('data/inventory_weekly.csv.gz')
    WHERE fiscal_week > 39
    GROUP BY 1, 2
)
SELECT CASE WHEN l.on_hand_units = 0 THEN '0 out of stock'
            WHEN a.weekly_demand = 0 THEN '6 no demand last 13 weeks'
            WHEN l.on_hand_units / a.weekly_demand < 2 THEN '1 under 2 weeks'
            WHEN l.on_hand_units / a.weekly_demand < 6 THEN '2 2 to 6 weeks'
            WHEN l.on_hand_units / a.weekly_demand < 13 THEN '3 6 to 13 weeks'
            WHEN l.on_hand_units / a.weekly_demand < 26 THEN '4 13 to 26 weeks'
            ELSE '5 over 26 weeks' END AS weeks_of_supply,
       COUNT(*) AS item_dcs,
       ROUND(SUM(l.on_hand_units * i.unit_cost)) AS on_hand_value
FROM last_week l
JOIN avg_demand a USING (dc_code, item_id)
JOIN read_csv_auto('data/items.csv') i USING (item_id)
GROUP BY 1
ORDER BY 1;

-- Q3: dead stock: on hand with no demand in the last 26 weeks, largest first
WITH last_demand AS (
    SELECT dc_code, item_id, MAX(CASE WHEN demand_units > 0 THEN fiscal_week END) AS last_demand_week
    FROM read_csv_auto('data/inventory_weekly.csv.gz')
    GROUP BY 1, 2
)
SELECT f.dc_code, f.item_id, i.category, f.on_hand_units,
       ROUND(f.on_hand_units * i.unit_cost) AS on_hand_value,
       COALESCE(d.last_demand_week, 0) AS last_demand_week
FROM read_csv_auto('data/inventory_weekly.csv.gz') f
JOIN last_demand d USING (dc_code, item_id)
JOIN read_csv_auto('data/items.csv') i USING (item_id)
WHERE f.fiscal_week = 52
  AND f.on_hand_units > 0
  AND COALESCE(d.last_demand_week, 0) <= 26
ORDER BY on_hand_value DESC
LIMIT 15;
