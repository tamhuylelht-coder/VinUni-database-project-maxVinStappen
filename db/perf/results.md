# Performance results

## Dataset

Generated and loaded by `python db/perf/big_generate.py` into the `rlms-perf` container (MySQL 8.4, port 3307). Measured on December 29, 2026.

| Item | Value |
|---|---|
| Seasons, races, drivers | 25, 600, 100 (20 per season) |
| `lap` rows | 712,279 |
| `penalty` rows | 6,000 |
| `expense` rows | 72,000 |
| Method | multi-row `INSERT`, 5,000 rows per transaction, indexes and foreign keys in place |
| Load time, all tables | 16.7 s |
| Copy `lap` into `lap_part` | 5.1 s |

## Query tuning

Measured by `python db/perf/tune.py`; full plans are in `plans.txt`. Each time is the median of five `EXPLAIN ANALYZE` runs after one warm-up run. "Before" means the index is `INVISIBLE`.

| Query | Index | Rows examined, before / after | Time before | Time after |
|---|---|---|---|---|
| Laps and pit stops of one driver | `ix_lap_driver` | 712,279 / 9,929 | 168 ms | 1.88 ms |
| Penalty points of one driver, last 12 months | `ix_penalty_driver` | 6,000 / 10 | 1.53 ms | 0.029 ms |
| Spending of one team in one season | `ix_expense_team` | 2,880 / 288 | 3.35 ms | 0.139 ms |

| Index | Plan before | Plan after | Why |
|---|---|---|---|
| `ix_lap_driver` | table scan on `lap` | covering index lookup | No other index starts with `driver_id`, and the new one holds every column the query reads. |
| `ix_penalty_driver` | table scan on `penalty` | covering index range scan | The index finds the driver and then only the dates inside the 12 months. |
| `ix_expense_team` | lookup on `fk_expense_season`, then filter by team | covering index lookup | Before, the rows of all ten teams in the season were read. |

## Partitioning

All laps of race 300 (1,302 rows):

| Table | Partitions read | Rows examined | Time |
|---|---|---|---|
| `lap` | none (not partitioned) | 1,302 | 0.256 ms |
| `lap_part` | `p3` only | 1,302 | 0.285 ms |

Partitioning did not make this query faster. The primary key already starts with `race_id`, so both tables read the same 1,302 rows. In a second run the order of the two times was reversed, so the difference is noise.

## Limits

One laptop, MySQL in Docker, data already in memory, one user at a time. The extra cost of the indexes on inserts was not measured.
