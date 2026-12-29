-- Query plan before and after indexing; run on rlms-perf
USE rlms;

-- Before: index hidden, full table scan
ALTER TABLE lap ALTER INDEX ix_lap_driver INVISIBLE;
EXPLAIN ANALYZE SELECT race_id, lap_no, lap_time_ms, pit_duration_ms FROM lap WHERE driver_id = 59;

-- After: index visible, covering lookup
ALTER TABLE lap ALTER INDEX ix_lap_driver VISIBLE;
EXPLAIN ANALYZE SELECT race_id, lap_no, lap_time_ms, pit_duration_ms FROM lap WHERE driver_id = 59;
