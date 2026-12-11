# Inventory health results (synthetic data)

800 items × 6 DCs = 4,800 item-DC combinations, 52 weeks of FY26.

## Where the money sits

- On hand at year end: **$14,806,240**. Excess and dead stock: **$4,707,773** (32%).
- Lost sales at cost over the year: **$4,125,618**, 54% of it on A items.

### Health buckets at year end

| health       |   item_dcs |   on_hand_value |   excess_value |
|:-------------|-----------:|----------------:|---------------:|
| Healthy      |      3,105 |       6,513,551 |              0 |
| Excess       |        675 |       6,136,907 |      3,300,600 |
| Dead         |        367 |       1,407,173 |      1,407,173 |
| At risk      |        507 |         748,609 |              0 |
| Out of stock |        146 |               0 |              0 |

### Average inventory value by ABC (value) and XYZ (variability)

| abc   |         X |         Y |         Z |
|:------|----------:|----------:|----------:|
| A     | 3,748,799 | 3,179,964 | 4,542,619 |
| B     |   744,067 |   467,795 | 1,530,147 |
| C     |   178,912 |   168,599 |   831,314 |

Item-DC counts:

| abc   |   X |   Y |   Z |
|:------|----:|----:|----:|
| A     | 912 | 354 | 395 |
| B     | 740 | 292 | 409 |
| C     | 553 | 343 | 802 |

## What-if: same demand, recommended settings

| policy               | avg_inventory_value   | unit_fill_rate   |   turns |
|:---------------------|:----------------------|:-----------------|--------:|
| Current settings     | $15,392,217           | 97.3%            |    9    |
| Recommended settings | $10,490,729           | 99.0%            |   13.46 |

Recommended settings carry **$4,901,488 less inventory on average (32%)** and lift unit fill rate from 97.3% to 99.0%. The simulation starts from recommended levels, so it shows the steady state, not the months of selling down the excess.

## By DC

| dc_code   | on_hand_value   | excess_value   | cogs        | avg_inv    | lost_sales_cost   |   turns | excess_share   |
|:----------|:----------------|:---------------|:------------|:-----------|:------------------|--------:|:---------------|
| DC01      | $3,311,468      | $1,003,288     | $32,250,287 | $3,504,095 | $882,672          |     9.2 | 30%            |
| DC02      | $2,500,171      | $784,055       | $24,076,610 | $2,556,604 | $797,934          |     9.4 | 31%            |
| DC03      | $2,084,250      | $712,474       | $19,575,719 | $2,200,964 | $589,517          |     8.9 | 34%            |
| DC04      | $2,919,464      | $865,125       | $27,226,515 | $3,042,177 | $765,082          |     8.9 | 30%            |
| DC05      | $1,831,693      | $601,747       | $16,639,647 | $1,898,791 | $538,331          |     8.8 | 33%            |
| DC06      | $2,159,194      | $741,083       | $18,690,020 | $2,189,586 | $552,082          |     8.5 | 34%            |
