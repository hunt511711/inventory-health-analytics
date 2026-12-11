# Inventory Health Analytics

Find the cash tied up in excess and dead stock across six distribution centers, see which items run out, and test new stocking settings on a year of demand before anyone changes a reorder point. Everything runs on seeded synthetic data.

![Health buckets](images/health_buckets.png)

## The problem

A six-DC network carries about $15M of inventory on 800 items. Planners set reorder points by hand, so some items sit on months of stock while others run out. Leadership wants to know:

- how much stock is excess or dead, and where;
- which items lose sales because they run out;
- what the reorder points should be, and what that does to inventory and service.

## Approach

1. **Synthetic year** (`generator/generate_data.py`). 800 items in 8 hardware categories, 6 DCs, 52 weeks. Demand comes in four patterns: steady, erratic, intermittent (sells in a few weeks only) and fading (demand stops partway through the year). Planners' current settings are deliberately uneven: 15% of items carry three times the safety stock they need, 18% carry less than half. The inventory itself comes from simulating those settings week by week, so on-hand, receipts and stockouts are consistent with each other.
2. **Classify** each item-DC (`inventory/policy.py`):
   - **ABC** by cost of goods shipped within each DC: A is the first 80% of value, B the next 15%, C the rest.
   - **XYZ** by demand variability (coefficient of variation): X under 0.5, Y under 1.0, Z above.
3. **Score health** at year end: Dead (stock but no demand for 26 weeks), Excess (more than 1.5× the recommended maximum), At risk (below safety stock), Out of stock, Healthy.
4. **Recommend settings.** Safety stock = z × weekly demand SD × √lead time, with 98% / 95% / 90% service for A / B / C. Order quantity covers 2 / 4 / 8 weeks of demand.
5. **Test them** (`inventory/simulate.py`). Replay the same 52 weeks of demand through a reorder-point simulation with the recommended settings and compare inventory, fill rate and turns.
6. **SQL** (`sql/inventory_health.sql`). ABC classes, weeks-of-supply buckets and the dead-stock list in DuckDB SQL that reads the CSVs directly. A test checks that the SQL ABC counts match Python's.

## Results

- **$4.7M of the $14.8M on hand at year end is excess or dead (32%).** Excess is $3.3M on 675 item-DCs; dead stock is $1.4M on 367.
- At the same time the network lost **$4.1M of sales at cost** to stockouts, 54% of it on A items.
- Recommended settings carry **$4.9M less inventory on average (32%)** and lift unit fill rate from **97.3% to 99.0%**. Turns go from 9.0 to 13.5.

![What-if](images/what_if_inventory.png)

Most of the money sits in A items with erratic demand, where a single fixed safety stock either overshoots or runs short:

![ABC-XYZ](images/abc_xyz_matrix.png)

| DC | On hand | Excess and dead | Share | Turns | Lost sales at cost |
|---|---:|---:|---:|---:|---:|
| DC01 Riverton | $3.31M | $1.00M | 30% | 9.2 | $0.88M |
| DC02 Maple Falls | $2.50M | $0.78M | 31% | 9.4 | $0.80M |
| DC03 Copper Ridge | $2.08M | $0.71M | 34% | 8.9 | $0.59M |
| DC04 Harbor Point | $2.92M | $0.87M | 30% | 8.9 | $0.77M |
| DC05 Prairie Glen | $1.83M | $0.60M | 33% | 8.8 | $0.54M |
| DC06 Sunmesa | $2.16M | $0.74M | 34% | 8.5 | $0.55M |

Full tables are in [docs/results.md](docs/results.md) and the SQL output in [docs/sql_results.md](docs/sql_results.md). `output/item_dc_health.csv` has every item-DC with its class, health bucket and recommended settings, ready to load into Power BI.

## Run it

```bash
pip install -r requirements.txt
python generator/generate_data.py   # data/
python analysis/run_analysis.py     # output/ and docs/results.md
python analysis/run_sql.py          # docs/sql_results.md
python analysis/make_charts.py      # images/
pytest
```

## Repository layout

```
generator/   synthetic data generator (seed 2718)
inventory/   ABC-XYZ classification, stocking policy, simulation
analysis/    analysis runner, SQL runner, charts
sql/         DuckDB SQL
data/        items, DCs, current settings, weekly inventory (gzipped CSV)
output/      item-level health and summaries
docs/        results
tests/       unit tests and the SQL-vs-Python check
```

## Notes

- All items, numbers and DC names are synthetic.
- The recommended settings use the same year of demand that they are tested on, so the what-if is optimistic. A production version would set them on one period and test on the next.
- The simulation starts from recommended levels, so it shows the steady state. Selling down today's excess would take months, and dead stock needs a clearance or return-to-vendor plan.
- Fill rate here is unit fill with lost sales. Lines-filled or order-filled rates would be lower.

## License

MIT
