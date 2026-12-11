# SQL query results

## Q1: ABC class per DC by cost of goods shipped (A = first 80% of value, B = next 15%, C = rest)

| dc_code   | abc   |   item_dcs |       cogs |
|:----------|:------|-----------:|-----------:|
| DC01      | A     |        279 | 25,825,240 |
| DC01      | B     |        240 |  4,820,646 |
| DC01      | C     |        281 |  1,604,400 |
| DC02      | A     |        271 | 19,275,531 |
| DC02      | B     |        236 |  3,597,713 |
| DC02      | C     |        293 |  1,203,366 |
| DC03      | A     |        278 | 15,666,467 |
| DC03      | B     |        243 |  2,936,812 |
| DC03      | C     |        279 |    972,440 |
| DC04      | A     |        276 | 21,802,778 |
| DC04      | B     |        241 |  4,067,853 |
| DC04      | C     |        283 |  1,355,884 |
| DC05      | A     |        278 | 13,322,430 |
| DC05      | B     |        241 |  2,486,797 |
| DC05      | C     |        281 |    830,419 |
| DC06      | A     |        279 | 14,966,977 |
| DC06      | B     |        240 |  2,795,215 |
| DC06      | C     |        281 |    927,828 |

## Q2: weeks of supply at year end, bucketed

| weeks_of_supply           |   item_dcs |   on_hand_value |
|:--------------------------|-----------:|----------------:|
| 0 out of stock            |        146 |               0 |
| 1 under 2 weeks           |       1014 |         908,426 |
| 2 2 to 6 weeks            |       1862 |       4,387,836 |
| 3 6 to 13 weeks           |        934 |       4,230,255 |
| 4 13 to 26 weeks          |        283 |       2,196,641 |
| 5 over 26 weeks           |        126 |       1,120,529 |
| 6 no demand last 13 weeks |        435 |       1,962,555 |

## Q3: dead stock: on hand with no demand in the last 26 weeks, largest first

| dc_code   | item_id   | category         |   on_hand_units |   on_hand_value |   last_demand_week |
|:----------|:----------|:-----------------|----------------:|----------------:|-------------------:|
| DC01      | I00627    | Seasonal         |             555 |          44,511 |                 14 |
| DC04      | I00597    | Paint & Sundries |             945 |          36,231 |                 19 |
| DC06      | I00597    | Paint & Sundries |             895 |          34,314 |                 22 |
| DC03      | I00627    | Seasonal         |             420 |          33,684 |                  9 |
| DC04      | I00545    | Hand Tools       |             819 |          32,899 |                 10 |
| DC03      | I00597    | Paint & Sundries |             777 |          29,790 |                  9 |
| DC05      | I00480    | Power Tools      |             383 |          28,878 |                 17 |
| DC04      | I00750    | Plumbing         |            1921 |          27,105 |                 12 |
| DC04      | I00551    | Seasonal         |            1486 |          26,168 |                 14 |
| DC04      | I00480    | Power Tools      |             335 |          25,259 |                 17 |
| DC02      | I00597    | Paint & Sundries |             610 |          23,387 |                 16 |
| DC03      | I00544    | Power Tools      |             185 |          20,611 |                 12 |
| DC01      | I00597    | Paint & Sundries |             528 |          20,244 |                 16 |
| DC02      | I00480    | Power Tools      |             259 |          19,529 |                 20 |
| DC01      | I00544    | Power Tools      |             171 |          19,051 |                 17 |
