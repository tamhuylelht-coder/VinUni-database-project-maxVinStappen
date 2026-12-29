USE rlms;
-- BEGIN indexes
-- One driver's laps and pit stops across races
CREATE INDEX ix_lap_driver ON lap
  (driver_id, race_id, lap_time_ms, pit_duration_ms);

-- One driver's penalty points in the last 12 months
CREATE INDEX ix_penalty_driver ON penalty
  (driver_id, issued_at, penalty_points);

-- Team spending per season, split by category
CREATE INDEX ix_expense_team ON expense
  (team_id, season_id, category, amount);
-- END indexes

-- BEGIN partition
-- Experiment only: lap without foreign keys
CREATE TABLE lap_part (
  race_id         INT      NOT NULL,
  driver_id       INT      NOT NULL,
  lap_no          SMALLINT NOT NULL,
  lap_time_ms     INT      NOT NULL,
  pit_duration_ms INT      NULL,
  PRIMARY KEY (race_id, driver_id, lap_no)
) ENGINE = InnoDB
PARTITION BY RANGE (race_id) (
  PARTITION p1 VALUES LESS THAN (121),
  PARTITION p2 VALUES LESS THAN (241),
  PARTITION p3 VALUES LESS THAN (361),
  PARTITION p4 VALUES LESS THAN (481),
  PARTITION p5 VALUES LESS THAN MAXVALUE
);
-- END partition
