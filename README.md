# blinkit-quick-commerce-analysis
Blinkit Quick-Commerce Delivery Bottleneck Diagnosis

# Setup and reproduction

Python 3.13.7 and MySQL Server 8.4.13 were used (the assignment requires Python 3.9+ and MySQL 8.0+). Reproduce the database setup and analysis in this order:

1. `python generate_data.py` writes `load_data.sql`.
2. Run `schema.sql` in MySQL, then run `load_data.sql` in the same session.
3. Run the labeled statements in `queries.sql` against `blinkit_ops`.
4. Run `python analysis.py` for the Python analysis.

The generator printed:

```text
{'clusters': 8, 'dark_stores': 17, 'categories': 6, 'orders': 4947}
```

The actual MySQL results from the loaded `blinkit_ops` database are:

| Generated data check | Result |
|---|---:|
| Clusters | 8 |
| Dark stores | 17 |
| Categories | 6 |
| Orders | 4947 |
| Sum of delivery_minutes | 45822 |
| Sum of order_value_inr | 1826582 |

The database reported MySQL 8.4.13, contained the four expected tables, and matched the generated row counts and sums. `schema.sql` and `load_data.sql` were not rerun because the database was already loaded. The composite index required by C10(b) was already present and was inspected rather than recreated.

# Part A

`schema.sql` defines the four specified tables and their primary/foreign-key constraints. `queries.sql` includes the count/sum checks, integrity checks A4a–A4c, and the A5 transaction sequence. All results below are from MySQL 8.4.13.

### A4a — Orphan orders

| orphan_orders |
|---:|
| 0 |

### A4b and A4c — Store counts

The MySQL `COUNT(orders.order_id)` and `COUNT(*)` results are:

| store_id | store_name | COUNT(order_id) | COUNT(*) |
|---:|---|---:|---:|
| 17 | Thane East Pilot DS-17 | 0 | 1 |
| 16 | Bannerghatta DS-16 | 197 | 197 |
| 8 | Mulund DS-8 | 206 | 206 |
| 7 | Thane West DS-7 | 241 | 241 |
| 15 | Electronic City DS-15 | 242 | 242 |
| 6 | Nerul DS-6 | 267 | 267 |
| 3 | Colaba DS-3 | 284 | 284 |
| 14 | MG Road DS-14 | 308 | 308 |
| 12 | Marathahalli DS-12 | 309 | 309 |
| 5 | Vashi DS-5 | 322 | 322 |
| 4 | Worli DS-4 | 331 | 331 |
| 11 | Whitefield DS-11 | 337 | 337 |
| 1 | Andheri West DS-1 | 339 | 339 |
| 10 | HSR Layout DS-10 | 352 | 352 |
| 13 | Indiranagar DS-13 | 378 | 378 |
| 2 | Bandra West DS-2 | 413 | 413 |
| 9 | Koramangala DS-9 | 421 | 421 |

For A4c, a `LEFT JOIN` still produces one placeholder row for a store with no matching order. `COUNT(*)` counts that joined row, whereas `COUNT(orders.order_id)` ignores its NULL order ID and returns zero, so the latter is the correct order count.

### A5 — Transaction and rollback

The transaction was run in the required order, with no `LIMIT` on the `DELETE`:

```sql
START TRANSACTION;
SELECT COUNT(*) FROM orders WHERE store_id = 16 AND order_week = 8;
DELETE FROM orders WHERE store_id = 16 AND order_week = 8;
SELECT COUNT(*) FROM orders;
ROLLBACK;
SELECT COUNT(*) FROM orders;
```

| Result | Count |
|---|---:|
| Store 16, week 8 before delete | 33 |
| Rows deleted inside transaction | 33 |
| Total orders inside transaction after delete | 4914 |
| Total orders after rollback | 4947 |

The delete was rolled back; the loaded database was left unchanged.

# Part B output

Full unedited output from `python -B analysis.py`:

```text
DAY-PART BOUNDARIES
hour 6: Morning
hour 10: Morning
hour 11: Afternoon
hour 15: Afternoon
hour 16: Evening
hour 20: Evening
hour 21: Late night
hour 23: Late night
stored day_part mismatches: 0

STORES WITH NO ORDERS
17: Thane East Pilot DS-17 (Thane-Mulund, Mumbai)
total orders loaded: 4947

ALL-ORDER STATISTICS
segment_stats: (4947, 76.6525166767738, 9.262583383869012, 2.082680715296182, 9)
computed compliant flag disagreements: 0
all-order mean pick minutes: 3.86
all-order mean ride minutes: 5.40

BY HOUR
segment                             orders  compliance %     mean delivery       std dev   mode
6                                       61          77.0              8.95          1.79      9
7                                      116          86.2              8.84          1.60     10
8                                      291          77.0              9.27          2.02      9
9                                      391          73.9              9.32          2.19      9
10                                     222          76.6              9.35          2.04      9
11                                     239          80.3              9.03          1.88      9
12                                     320          79.7              9.09          1.91      8
13                                     363          77.7              9.08          2.02      9
14                                     226          84.1              9.05          1.88      9
15                                     190          81.6              9.14          1.65      9
16                                     255          75.3              9.45          2.37     10
17                                     273          74.7              9.49          2.35      8
18                                     428          72.9              9.41          2.23      9
19                                     559          73.2              9.43          2.25      9
20                                     446          74.7              9.39          2.22      8
21                                     306          75.8              9.23          1.84      9
22                                     170          82.9              8.99          1.77      9
23                                      91          71.4              9.30          1.95      9
qualifying-hour extremes (n >= 100): lowest=18 (72.9%), highest=7 (86.2%)

BY CLUSTER
segment                             orders  compliance %     mean delivery       std dev   mode
Andheri-Bandra West                    752          52.5             10.63          2.62     10
South Mumbai                           615          92.0              8.27          1.62      8
Navi Mumbai                            589          82.9              9.01          1.60      9
Thane-Mulund                           447          75.2              9.32          1.90      9
Koramangala-HSR                        773          78.3              9.13          2.01      8
Whitefield-Marathahalli                646          67.2              9.85          2.08      9
Indiranagar-CBD                        686          89.9              8.46          1.64      9
Electronic City-Bannerghatta           439          80.0              9.21          1.59      9

BY CATEGORY
segment                             orders  compliance %     mean delivery       std dev   mode
Fresh Produce                         1158          73.1              9.41          2.21      9
Dairy and Eggs                         923          77.4              9.24          2.03      9
Snacks and Beverages                  1012          78.3              9.11          2.09      9
Staples and Grains                     779          76.0              9.31          1.96      9
Personal Care                          523          80.7              9.10          2.01      9
Home and Cleaning                      552          77.0              9.36          2.08      9

BY DAY PART
segment                             orders  compliance %     mean delivery       std dev   mode
Morning                               1081          76.8              9.24          2.04      9
Afternoon                             1338          80.3              9.08          1.90      9
Evening                               1961          73.9              9.43          2.27      9
Late night                             567          77.2              9.17          1.84      9

ALL 32 CLUSTER-DAY-PART CELLS
cluster                            day part      orders  compliance %     mean delivery       std dev   mode  qualifies
Andheri-Bandra West                Morning          166          78.9              9.00          1.77      9        yes
Andheri-Bandra West                Afternoon        205          82.0              9.12          1.68     10        yes
Andheri-Bandra West                Evening          294           9.2             13.04          1.83     13        yes
Andheri-Bandra West                Late night        87          79.3              9.14          1.72      9         no
South Mumbai                       Morning          125          88.8              8.46          1.71      9        yes
South Mumbai                       Afternoon        174          94.8              8.10          1.60      8        yes
South Mumbai                       Evening          260          91.9              8.26          1.59      8        yes
South Mumbai                       Late night        56          91.1              8.45          1.55      9         no
Navi Mumbai                        Morning          122          84.4              9.07          1.50      9        yes
Navi Mumbai                        Afternoon        158          80.4              9.17          1.61      8        yes
Navi Mumbai                        Evening          238          82.8              8.96          1.60      9        yes
Navi Mumbai                        Late night        71          85.9              8.72          1.65      9         no
Thane-Mulund                       Morning          110          80.0              9.11          1.60      9        yes
Thane-Mulund                       Afternoon        111          82.9              8.98          1.67      9        yes
Thane-Mulund                       Evening          177          85.3              8.90          1.61      9        yes
Thane-Mulund                       Late night        49          10.2             12.08          1.64     11         no
Koramangala-HSR                    Morning          172          88.4              8.79          1.53      9        yes
Koramangala-HSR                    Afternoon        214          59.8              9.99          2.58      8        yes
Koramangala-HSR                    Evening          293          83.6              8.78          1.73      8        yes
Koramangala-HSR                    Late night        94          85.1              8.94          1.43      8         no
Whitefield-Marathahalli            Morning          151          23.8             11.90          2.22     12        yes
Whitefield-Marathahalli            Afternoon        174          79.3              9.22          1.63      9        yes
Whitefield-Marathahalli            Evening          247          81.0              9.26          1.57     10        yes
Whitefield-Marathahalli            Late night        74          81.1              9.09          1.47      9         no
Indiranagar-CBD                    Morning          156          92.3              8.29          1.54      8        yes
Indiranagar-CBD                    Afternoon        177          91.0              8.55          1.62      9        yes
Indiranagar-CBD                    Evening          271          89.7              8.45          1.66      8        yes
Indiranagar-CBD                    Late night        82          84.1              8.61          1.77      8         no
Electronic City-Bannerghatta       Morning           79          82.3              9.22          1.65      9         no
Electronic City-Bannerghatta       Afternoon        125          76.0              9.34          1.63      9        yes
Electronic City-Bannerghatta       Evening          181          81.8              9.10          1.58      9        yes
Electronic City-Bannerghatta       Late night        54          79.6              9.24          1.43      9         no
qualifying cells (n >= 100): 23
bottleneck rank 1: Andheri-Bandra West | Evening | orders=294 | compliance=9.2% | late_orders=267
bottleneck rank 2: Whitefield-Marathahalli | Morning | orders=151 | compliance=23.8% | late_orders=115
bottleneck rank 3: Koramangala-HSR | Afternoon | orders=214 | compliance=59.8% | late_orders=86
worst nonqualifying cell: Thane-Mulund | Late night | orders=49 | compliance=10.2%
all late orders: 1155
late-order share Andheri-Bandra West | Evening: 267/1155 = 23.1%
late-order share Whitefield-Marathahalli | Morning: 115/1155 = 10.0%
late-order share Koramangala-HSR | Afternoon: 86/1155 = 7.4%

STAGE AND CATEGORY DIAGNOSIS
Andheri-Bandra West | Evening: mean_pick=7.59 (excess +3.73), mean_ride=5.45 (excess +0.05), stage=picking
  category Fresh Produce: orders=71, compliance=9.9%, gap=-0.7 pp
  category Dairy and Eggs: orders=46, compliance=6.5%, gap=2.7 pp
  category Snacks and Beverages: orders=61, compliance=6.6%, gap=2.6 pp
  category Staples and Grains: orders=44, compliance=9.1%, gap=0.1 pp
  category Personal Care: orders=36, compliance=11.1%, gap=-1.9 pp
  category Home and Cleaning: orders=36, compliance=13.9%, gap=-4.7 pp
  category-driven: no
Whitefield-Marathahalli | Morning: mean_pick=3.58 (excess -0.28), mean_ride=8.32 (excess +2.92), stage=riding
  category Fresh Produce: orders=37, compliance=29.7%, gap=-5.9 pp
  category Dairy and Eggs: orders=34, compliance=20.6%, gap=3.3 pp
  category Snacks and Beverages: orders=34, compliance=20.6%, gap=3.3 pp
  category-driven: no
Koramangala-HSR | Afternoon: mean_pick=4.83 (excess +0.97), mean_ride=5.16 (excess -0.25), stage=picking
  category Fresh Produce: orders=71, compliance=8.5%, gap=51.4 pp
  category Dairy and Eggs: orders=32, compliance=90.6%, gap=-30.8 pp
  category Snacks and Beverages: orders=42, compliance=88.1%, gap=-28.3 pp
  category Staples and Grains: orders=24, compliance=75.0%, gap=-15.2 pp
  category Personal Care: orders=20, compliance=95.0%, gap=-35.2 pp
  category Home and Cleaning: orders=25, compliance=76.0%, gap=-16.2 pp
  category-driven: yes
  category comparison Fresh Produce: category mean pick=7.52; other orders mean pick=3.49

OUTSIDE-BOTTLENECK BASELINE
outside bottleneck cells: orders=4288, compliance=84.0%
expected gain formula baseline B = outside compliance = 84.0%
target gain Andheri-Bandra West | Evening: 294 * (83.9785 - 9.1837) / 100 = 219.90 orders, rounded 220
target gain Whitefield-Marathahalli | Morning: 151 * (83.9785 - 23.8411) / 100 = 90.81 orders, rounded 91
target gain Koramangala-HSR | Afternoon: 214 * (83.9785 - 59.8131) / 100 = 51.71 orders, rounded 52

FRESH PRODUCE HYPOTHESIS FUNCTION (outside Koramangala-HSR Afternoon)
Fresh Produce: orders=1087, compliance=77.4%
All other categories: orders=3646, compliance=77.4%
Fresh Produce compliance deficit: 0.1 percentage points

CITY WEEKLY COMPLIANCE (Python data for C8)
city          week  orders  compliance %
Bengaluru        1     273          85.0
Bengaluru        2     289          84.8
Bengaluru        3     296          83.1
Bengaluru        4     302          78.5
Bengaluru        5     339          80.2
Bengaluru        6     347          77.2
Bengaluru        7     343          72.6
Bengaluru        8     355          72.7
Mumbai           1     287          83.6
Mumbai           2     287          78.0
Mumbai           3     297          75.8
Mumbai           4     308          75.6
Mumbai           5     288          74.7
Mumbai           6     297          74.7
Mumbai           7     317          62.8
Mumbai           8     322          70.5

CITY WEEKLY TREND (weeks 1-2 versus weeks 7-8)
Bengaluru | all: weeks 1-2 orders=562, compliance=84.9%; weeks 7-8 orders=698, compliance=72.6%; fall=12.2 pp
Bengaluru | outside bottlenecks: weeks 1-2 orders=475, compliance=89.1%; weeks 7-8 orders=590, compliance=78.0%; fall=11.1 pp
Bengaluru | fall removed when bottleneck cells are excluded: 1.2 pp
Mumbai | all: weeks 1-2 orders=574, compliance=80.8%; weeks 7-8 orders=639, compliance=66.7%; fall=14.2 pp
Mumbai | outside bottlenecks: weeks 1-2 orders=512, compliance=87.7%; weeks 7-8 orders=547, compliance=77.5%; fall=10.2 pp
Mumbai | fall removed when bottleneck cells are excluded: 4.0 pp
```

### Python/SQL bottleneck reconciliation

| Cell | Orders (Python) | Orders (SQL) | Compliance % (Python) | Compliance % (SQL) | Late orders (Python) | Late orders (SQL) | Match |
|---|---:|---:|---:|---:|---:|---:|---|
| Andheri-Bandra West / Evening | 294 | 294 | 9.2 | 9.2 | 267 | 267 | yes |
| Whitefield-Marathahalli / Morning | 151 | 151 | 23.8 | 23.8 | 115 | 115 | yes |
| Koramangala-HSR / Afternoon | 214 | 214 | 59.8 | 59.8 | 86 | 86 | yes |

Counts and late-order counts match exactly; the displayed compliance rates agree within the required 0.1 percentage-point tolerance.

# Part C

The following are actual result sets from the loaded MySQL 8.4.13 database. The matching Python segment results appear in Part B.

### C1 — by city

| city | orders | compliance_pct | avg_delivery_minutes |
|---|---:|---:|---:|
| Bengaluru | 2544 | 78.9 | 9.15 |
| Mumbai | 2403 | 74.3 | 9.39 |

### C2 — by hour

| order_hour | orders | compliance_pct | avg_delivery_minutes |
|---:|---:|---:|---:|
| 6 | 61 | 77.0 | 8.95 |
| 7 | 116 | 86.2 | 8.84 |
| 8 | 291 | 77.0 | 9.27 |
| 9 | 391 | 73.9 | 9.32 |
| 10 | 222 | 76.6 | 9.35 |
| 11 | 239 | 80.3 | 9.03 |
| 12 | 320 | 79.7 | 9.09 |
| 13 | 363 | 77.7 | 9.08 |
| 14 | 226 | 84.1 | 9.05 |
| 15 | 190 | 81.6 | 9.14 |
| 16 | 255 | 75.3 | 9.45 |
| 17 | 273 | 74.7 | 9.49 |
| 18 | 428 | 72.9 | 9.41 |
| 19 | 559 | 73.2 | 9.43 |
| 20 | 446 | 74.7 | 9.39 |
| 21 | 306 | 75.8 | 9.23 |
| 22 | 170 | 82.9 | 8.99 |
| 23 | 91 | 71.4 | 9.30 |

### C3 — by cluster

| cluster_name | city | orders | compliance_pct | avg_delivery_minutes |
|---|---|---:|---:|---:|
| Andheri-Bandra West | Mumbai | 752 | 52.5 | 10.63 |
| Whitefield-Marathahalli | Bengaluru | 646 | 67.2 | 9.85 |
| Thane-Mulund | Mumbai | 447 | 75.2 | 9.32 |
| Koramangala-HSR | Bengaluru | 773 | 78.3 | 9.13 |
| Electronic City-Bannerghatta | Bengaluru | 439 | 80.0 | 9.21 |
| Navi Mumbai | Mumbai | 589 | 82.9 | 9.01 |
| Indiranagar-CBD | Bengaluru | 686 | 89.9 | 8.46 |
| South Mumbai | Mumbai | 615 | 92.0 | 8.27 |

### C4 — by category

| category_name | orders | compliance_pct | avg_delivery_minutes |
|---|---:|---:|---:|
| Fresh Produce | 1158 | 73.1 | 9.41 |
| Staples and Grains | 779 | 76.0 | 9.31 |
| Home and Cleaning | 552 | 77.0 | 9.36 |
| Dairy and Eggs | 923 | 77.4 | 9.24 |
| Snacks and Beverages | 1012 | 78.3 | 9.11 |
| Personal Care | 523 | 80.7 | 9.10 |

### C5 — three bottleneck patterns

| cluster_name | day_part | orders | compliance_pct | rnk |
|---|---|---:|---:|---:|
| Andheri-Bandra West | Evening | 294 | 9.2 | 1 |
| Whitefield-Marathahalli | Morning | 151 | 23.8 | 2 |
| Koramangala-HSR | Afternoon | 214 | 59.8 | 3 |

### C6 — worst cluster in each city

| city | cluster_name | orders | compliance_pct |
|---|---|---:|---:|
| Bengaluru | Whitefield-Marathahalli | 646 | 67.2 |
| Mumbai | Andheri-Bandra West | 752 | 52.5 |

### C7 — stores far below the network

| store_id | store_name | orders | compliance_pct |
|---:|---|---:|---:|
| 1 | Andheri West DS-1 | 339 | 52.2 |
| 2 | Bandra West DS-2 | 413 | 52.8 |

### C8 — weekly trend

| city | order_week | orders | compliance_pct |
|---|---:|---:|---:|
| Bengaluru | 1 | 273 | 85.0 |
| Bengaluru | 2 | 289 | 84.8 |
| Bengaluru | 3 | 296 | 83.1 |
| Bengaluru | 4 | 302 | 78.5 |
| Bengaluru | 5 | 339 | 80.2 |
| Bengaluru | 6 | 347 | 77.2 |
| Bengaluru | 7 | 343 | 72.6 |
| Bengaluru | 8 | 355 | 72.7 |
| Mumbai | 1 | 287 | 83.6 |
| Mumbai | 2 | 287 | 78.0 |
| Mumbai | 3 | 297 | 75.8 |
| Mumbai | 4 | 308 | 75.6 |
| Mumbai | 5 | 288 | 74.7 |
| Mumbai | 6 | 297 | 74.7 |
| Mumbai | 7 | 317 | 62.8 |
| Mumbai | 8 | 322 | 70.5 |

### C9 — late-order cells

| cluster_name | day_part | late_orders | late_order_value_inr |
|---|---|---:|---:|
| Andheri-Bandra West | Evening | 267 | 100062 |
| Whitefield-Marathahalli | Morning | 115 | 39178 |
| Koramangala-HSR | Afternoon | 86 | 28377 |

### C9b — total late orders

| late_orders |
|---:|
| 1155 |

### C10 — index

#### C10(a) — distinct counts and selectivity

Actual MySQL result:

| orders | distinct_order_id | distinct_store_id | distinct_category_id | distinct_order_hour | distinct_day_part |
|---:|---:|---:|---:|---:|---:|
| 4947 | 4947 | 16 | 6 | 18 | 4 |

Selectivity = distinct values ÷ 4947 rows:

| Column | Distinct values | Selectivity |
|---|---:|---:|
| order_id | 4947 | 1.0000 |
| store_id | 16 | 0.0032 |
| category_id | 6 | 0.0012 |
| order_hour | 18 | 0.0036 |
| day_part | 4 | 0.0008 |

Among `store_id`, `category_id`, `order_hour`, and `day_part`, `day_part` has the lowest single-column selectivity at 0.0008. A low-selectivity column is a poor stand-alone index because it narrows a scan to only a few broad values. `store_id` and `order_hour` also have low individual selectivity, so the composite index is justified by the pair's combined use in filters, not either column alone.

#### C10(b) — composite index

The database already contained `idx_orders_store_hour`; it was not recreated. These are the two rows returned by `SHOW INDEX` for that index:

| Key_name | Seq_in_index | Column_name |
|---|---:|---|
| idx_orders_store_hour | 1 | store_id |
| idx_orders_store_hour | 2 | order_hour |

#### C10(c) — left-prefix filters

`store_id = 5` can use the index's leftmost prefix; `store_id = 5 AND order_hour = 19` can use both columns; `order_hour = 19` alone cannot efficiently use this index because it skips the leftmost `store_id` column.

# D1 — Diagnosis

### Bottleneck patterns

The three rows are supported by actual MySQL C5/C9 results and reconciled with the Python output.

| Rank | Cluster | City | Day part | Orders | Compliance % | Late orders | Share of all late orders (%) | Slow stage | Category-driven |
|---:|---|---|---|---:|---:|---:|---:|---|---|
| 1 | Andheri-Bandra West | Mumbai | Evening | 294 | 9.2 | 267 | 23.1 | Picking | No |
| 2 | Whitefield-Marathahalli | Bengaluru | Morning | 151 | 23.8 | 115 | 10.0 | Riding | No |
| 3 | Koramangala-HSR | Bengaluru | Afternoon | 214 | 59.8 | 86 | 7.4 | Picking | Yes — Fresh Produce |

### H1 — “In each of the three bottleneck patterns the delay comes from one stage only.”

**Hypothesis:** Each bottleneck has exactly one stage whose mean excess is at least 0.5 minute.

**Test:** Part B `STAGE AND CATEGORY DIAGNOSIS`, using mean stage excess over all orders and the 0.5-minute threshold.

**Numbers:**

| Pattern | Pick excess (min) | Ride excess (min) |
|---|---:|---:|
| Andheri-Bandra West / Evening | +3.73 | +0.05 |
| Whitefield-Marathahalli / Morning | -0.28 | +2.92 |
| Koramangala-HSR / Afternoon | +0.97 | -0.25 |

**Verdict:** Confirmed for all three patterns.

**Interpretation:** Each cell has one, and only one, stage above the 0.5-minute excess cutoff.

### H2 — “Fresh Produce orders are slow in every cluster, not in one place only.”

**Hypothesis:** Fresh Produce performs worse than other categories outside Koramangala-HSR Afternoon.

**Test:** The executed `D1-H2` query in `queries.sql`, with the exclusion of Koramangala-HSR Afternoon.

**Numbers (MySQL result):**

| Category group | Orders | Compliance % |
|---|---:|---:|
| All other categories | 3646 | 77.4 |
| Fresh Produce | 1087 | 77.4 |

**Verdict:** Rejected. The unrounded Fresh Produce deficit is 0.1 percentage points, below the 2-point rejection cutoff.

**Interpretation:** Outside the one excluded cell, this data does not support a network-wide Fresh Produce slowdown.

### H3 — “The three bottleneck patterns explain the fall in compliance between weeks 1–2 and weeks 7–8 in both cities.”

**Hypothesis:** Removing the three patterns leaves less than a 2-point fall in each city.

**Test:** Part B `CITY WEEKLY TREND`, comparing all city orders with orders outside the three patterns; C8 SQL weekly results match the Python weekly groups.

**Numbers:**

The fall removed is calculated from unrounded compliance rates; displayed one-decimal falls may not subtract to the displayed difference.

| City | All-orders fall (pp) | Outside-pattern fall (pp) | Fall removed (pp) |
|---|---:|---:|---:|
| Bengaluru | 12.2 | 11.1 | 1.2 |
| Mumbai | 14.2 | 10.2 | 4.0 |

**Verdict:** Rejected for both cities; each outside-pattern fall is at least 5 points.

**Interpretation:** A substantial decline remains outside the three targeted cells, so the three fixes will not address the broader deterioration.

### Diagnosis summary

The three worst qualifying patterns are Andheri-Bandra West/Evening (9.2% compliance; picking), Whitefield-Marathahalli/Morning (23.8%; riding), and Koramangala-HSR/Afternoon (59.8%; picking). Only the Koramangala-HSR afternoon cell is category-driven: Fresh Produce compliance is 8.5%, 51.4 points below that cell, and its mean pick time is 7.52 minutes versus 3.49 for other orders there. Together the cells contain 659 of 4947 orders (13.3%) and 468 of 1155 late orders (40.5%). These patterns are priority targets, not a complete explanation of the citywide decline: outside them, compliance still falls 11.1 points in Bengaluru and 10.2 points in Mumbai between the specified week groups.

# D2 — Dashboard specification

The figures in the display tables come from the executed C2/C8/C9/C9b queries or the Python cell analysis specified by the assignment.

### Sheet 1 — Weekly compliance by city

- **Chart:** Line chart.
- **Fields:** `order_week` — Dimension; `city` — Dimension; `compliance_pct` — Measure; `orders` — Measure for the accompanying table.
- **Horizontal axis:** `order_week`. **Vertical axis:** `compliance_pct`. **Colour:** `city`.
- **Data query:** C8 (actual MySQL result).

| City | Week | Orders | Compliance % |
|---|---:|---:|---:|
| Bengaluru | 1 | 273 | 85.0 |
| Bengaluru | 2 | 289 | 84.8 |
| Bengaluru | 3 | 296 | 83.1 |
| Bengaluru | 4 | 302 | 78.5 |
| Bengaluru | 5 | 339 | 80.2 |
| Bengaluru | 6 | 347 | 77.2 |
| Bengaluru | 7 | 343 | 72.6 |
| Bengaluru | 8 | 355 | 72.7 |
| Mumbai | 1 | 287 | 83.6 |
| Mumbai | 2 | 287 | 78.0 |
| Mumbai | 3 | 297 | 75.8 |
| Mumbai | 4 | 308 | 75.6 |
| Mumbai | 5 | 288 | 74.7 |
| Mumbai | 6 | 297 | 74.7 |
| Mumbai | 7 | 317 | 62.8 |
| Mumbai | 8 | 322 | 70.5 |

**Conclusion:** Compliance trends downward in both cities, with neither city's decline confined to one week.

### Sheet 2 — Compliance by hour

- **Chart:** Bar chart.
- **Fields:** `order_hour` — Dimension; `compliance_pct` — Measure; `orders` — Measure for the accompanying table.
- **Horizontal axis:** `order_hour`. **Vertical axis:** `compliance_pct`. **Colour:** none.
- **Data query:** C2 (actual MySQL result).

| Hour | Orders | Compliance % |
|---:|---:|---:|
| 6 | 61 | 77.0 |
| 7 | 116 | 86.2 |
| 8 | 291 | 77.0 |
| 9 | 391 | 73.9 |
| 10 | 222 | 76.6 |
| 11 | 239 | 80.3 |
| 12 | 320 | 79.7 |
| 13 | 363 | 77.7 |
| 14 | 226 | 84.1 |
| 15 | 190 | 81.6 |
| 16 | 255 | 75.3 |
| 17 | 273 | 74.7 |
| 18 | 428 | 72.9 |
| 19 | 559 | 73.2 |
| 20 | 446 | 74.7 |
| 21 | 306 | 75.8 |
| 22 | 170 | 82.9 |
| 23 | 91 | 71.4 |

**Conclusion:** Among hours with at least 100 orders, hour 18 has the lowest compliance (72.9%) and hour 7 the highest (86.2%); hour 23's lower observed rate has only 91 orders.

### Sheet 3 — Cluster by day-part heat map

- **Chart:** Heat map.
- **Fields:** `cluster_name` — Dimension; `day_part` — Dimension; `compliance_pct` — Measure; `orders` — Measure.
- **Rows:** `cluster_name`. **Columns:** `day_part`. **Colour intensity:** `compliance_pct`. **Cell label:** `orders`; flag cells with fewer than 100 orders.
- **Data query:** All 32 cells from Part B task 5; C5 identifies the three qualifying bottlenecks (actual MySQL result).

| Cluster | Day part | Orders | Compliance % | Under 100 orders |
|---|---|---:|---:|---|
| Andheri-Bandra West | Morning | 166 | 78.9 | No |
| Andheri-Bandra West | Afternoon | 205 | 82.0 | No |
| Andheri-Bandra West | Evening | 294 | 9.2 | No |
| Andheri-Bandra West | Late night | 87 | 79.3 | Yes |
| South Mumbai | Morning | 125 | 88.8 | No |
| South Mumbai | Afternoon | 174 | 94.8 | No |
| South Mumbai | Evening | 260 | 91.9 | No |
| South Mumbai | Late night | 56 | 91.1 | Yes |
| Navi Mumbai | Morning | 122 | 84.4 | No |
| Navi Mumbai | Afternoon | 158 | 80.4 | No |
| Navi Mumbai | Evening | 238 | 82.8 | No |
| Navi Mumbai | Late night | 71 | 85.9 | Yes |
| Thane-Mulund | Morning | 110 | 80.0 | No |
| Thane-Mulund | Afternoon | 111 | 82.9 | No |
| Thane-Mulund | Evening | 177 | 85.3 | No |
| Thane-Mulund | Late night | 49 | 10.2 | Yes |
| Koramangala-HSR | Morning | 172 | 88.4 | No |
| Koramangala-HSR | Afternoon | 214 | 59.8 | No |
| Koramangala-HSR | Evening | 293 | 83.6 | No |
| Koramangala-HSR | Late night | 94 | 85.1 | Yes |
| Whitefield-Marathahalli | Morning | 151 | 23.8 | No |
| Whitefield-Marathahalli | Afternoon | 174 | 79.3 | No |
| Whitefield-Marathahalli | Evening | 247 | 81.0 | No |
| Whitefield-Marathahalli | Late night | 74 | 81.1 | Yes |
| Indiranagar-CBD | Morning | 156 | 92.3 | No |
| Indiranagar-CBD | Afternoon | 177 | 91.0 | No |
| Indiranagar-CBD | Evening | 271 | 89.7 | No |
| Indiranagar-CBD | Late night | 82 | 84.1 | Yes |
| Electronic City-Bannerghatta | Morning | 79 | 82.3 | Yes |
| Electronic City-Bannerghatta | Afternoon | 125 | 76.0 | No |
| Electronic City-Bannerghatta | Evening | 181 | 81.8 | No |
| Electronic City-Bannerghatta | Late night | 54 | 79.6 | Yes |

**Conclusion:** The weakest qualifying cells are sharply localized; mark all nine cells below the 100-order threshold so their low or high rates are not mistaken for equally reliable patterns.

### Sheet 4 — Where the late orders come from

- **Chart:** Pie chart.
- **Fields:** `late_order_group` — Dimension; `late_orders` — Measure; `share_of_all_late_orders_pct` — Measure used as the label.
- **Segments:** Three bottleneck patterns plus all other cells. **Size:** `late_orders`. **Label:** share of all late orders.
- **Data query:** C9 and C9b (actual MySQL results).

| Late-order group | Late orders | Share of all late orders (%) |
|---|---:|---:|
| Andheri-Bandra West / Evening | 267 | 23.1 |
| Whitefield-Marathahalli / Morning | 115 | 10.0 |
| Koramangala-HSR / Afternoon | 86 | 7.4 |
| All other cells | 687 | 59.5 |

**Conclusion:** The three priority patterns account for 468 of 1155 late orders (40.5%); most late orders (59.5%) remain elsewhere.

# D3 — Prioritised fixes

The outside-pattern baseline **B** is 83.9785% compliance for 4288 orders. Each target is to bring its cell to B. The gains below use unrounded rates and are rounded to whole recovered late orders over the eight weeks; cell counts, compliance and late-order counts reconcile with C5/C9/C9b.

| Priority | Target cell | Evidence | Concrete action | Target and expected gain | Effort | Side-effect or risk | How success will be verified |
|---:|---|---|---|---|---|---|---|
| 1 | Andheri-Bandra West / Evening | Picking excess +3.73 min versus ride excess +0.05; no category gap reaches 20 pp. | Add a dedicated evening picker/packing station and rebalance picker coverage across the two cluster stores during 16:00–20:59. | 83.9785% target; `294 × (83.9785 − 9.1837) / 100 = 219.90`, or **220** expected recovered late orders. | Medium — requires staffing and station scheduling at the affected stores. | Extra staffed capacity may be underused if evening demand shifts. | Re-run Part B stage/cell analysis and C5/C9; watch cell compliance rise toward 83.98% and late orders fall from 267. |
| 2 | Whitefield-Marathahalli / Morning | Ride excess +2.92 min; pick excess −0.28; no category gap reaches 20 pp. | Pre-position riders near morning demand hotspots and tune dispatch/routing coverage for 08:00–10:59. | 83.9785% target; `151 × (83.9785 − 23.8411) / 100 = 90.81`, or **91** expected recovered late orders. | Medium — requires demand-based rider staging and dispatch coordination. | Staging can increase rider idle time or reduce availability in adjacent zones. | Re-run Part B stage/cell analysis and C5/C9; watch cell compliance rise toward 83.98% and late orders fall from 115. |
| 3 | Koramangala-HSR / Afternoon | Picking excess +0.97 min; Fresh Produce is category-driven (8.5% compliance, 51.4 pp below cell; 7.52 min mean pick versus 3.49 for other orders). | Create a Fresh Produce pick lane with a dedicated 11:00–15:59 picker and pre-stage high-turn produce items in the two cluster stores. | 83.9785% target; `214 × (83.9785 − 59.8131) / 100 = 51.71`, or **52** expected recovered late orders. | Medium — needs a category-specific pick workflow and short-window staffing. | Pre-staging perishables can increase spoilage if demand forecasts are inaccurate. | Re-run Part B category/stage analysis and C5/C9; watch Fresh Produce compliance in this cell rise from 8.5% and overall cell compliance approach 83.98%. |
