USE rlms;
-- BEGIN classification
-- Provisional order and points, after penalties
CREATE VIEW v_race_classification AS
WITH pen AS (
  SELECT race_id, driver_id,
         SUM(time_penalty_s) AS penalty_s,
         MAX(is_dsq) AS is_dsq
  FROM penalty
  GROUP BY race_id, driver_id
), res AS (
  SELECT rr.race_id, rr.driver_id, rr.team_id,
         rr.status, rr.laps_completed, rr.grid_pos,
         rr.total_time_ms
           + COALESCE(pen.penalty_s, 0) * 1000
           AS adjusted_time_ms,
         COALESCE(pen.is_dsq, 0) AS is_dsq,
         (rr.status = 'finished'
           AND COALESCE(pen.is_dsq, 0) = 0)
           AS is_classified
  FROM race_result rr
  LEFT JOIN pen ON pen.race_id = rr.race_id
       AND pen.driver_id = rr.driver_id
), ranked AS (
  SELECT res.*,
         CASE WHEN is_classified THEN
           ROW_NUMBER() OVER (
             PARTITION BY race_id
             ORDER BY is_classified DESC,
                      laps_completed DESC,
                      adjusted_time_ms,
                      grid_pos, driver_id)
         END AS provisional_pos
  FROM res
)
SELECT ranked.race_id, ranked.driver_id,
       ranked.team_id, ranked.status, ranked.is_dsq,
       ranked.laps_completed,
       ranked.adjusted_time_ms,
       ranked.provisional_pos,
       COALESCE(ps.points, 0) AS provisional_points
FROM ranked
LEFT JOIN points_scheme ps
       ON ps.position = ranked.provisional_pos;
-- END classification

-- BEGIN drivers
-- Championship points, finalized races only
CREATE VIEW v_driver_standings AS
SELECT t.*,
       RANK() OVER (
         PARTITION BY season_id
         ORDER BY total_points DESC, wins DESC)
         AS standing
FROM (
  SELECT r.season_id, rr.driver_id,
         d.name AS driver_name,
         SUM(COALESCE(ps.points, 0)) AS total_points,
         SUM(COALESCE(rr.final_pos = 1, 0)) AS wins
  FROM race_result rr
  JOIN race r ON r.race_id = rr.race_id
       AND r.status = 'finalized'
  JOIN driver d ON d.driver_id = rr.driver_id
  LEFT JOIN points_scheme ps
         ON ps.position = rr.final_pos
  GROUP BY r.season_id, rr.driver_id, d.name
) t;
-- END drivers

-- BEGIN costcap
-- Marketing and driver salaries do not count
CREATE VIEW v_cost_cap_status AS
SELECT s.*,
       CASE WHEN spent <= cost_cap_amount
              THEN 'within_cap'
            WHEN spent <= cost_cap_amount * 1.05
              THEN 'minor'
            ELSE 'material' END AS breach,
       CASE WHEN spent <= cost_cap_amount
              THEN 0
            WHEN spent <= cost_cap_amount * 1.05
              THEN 10
            ELSE 25 END AS points_deduction
FROM (
  SELECT se.season_id, t.team_id,
         t.name AS team_name, se.cost_cap_amount,
         COALESCE(SUM(e.amount), 0) AS spent
  FROM season se
  CROSS JOIN team t
  LEFT JOIN expense e
         ON e.season_id = se.season_id
        AND e.team_id = t.team_id
        AND e.category NOT IN
            ('marketing', 'driver_salary')
  GROUP BY se.season_id, t.team_id, t.name,
           se.cost_cap_amount
) s;
-- END costcap

-- BEGIN constructors
-- Finalized races, minus the cost-cap deduction
CREATE VIEW v_constructor_standings AS
SELECT t.*,
       RANK() OVER (
         PARTITION BY season_id
         ORDER BY total_points DESC, wins DESC)
         AS standing
FROM (
  SELECT r.season_id, rr.team_id, c.team_name,
         SUM(COALESCE(ps.points, 0)) AS race_points,
         c.points_deduction,
         SUM(COALESCE(ps.points, 0))
           - c.points_deduction AS total_points,
         SUM(COALESCE(rr.final_pos = 1, 0)) AS wins
  FROM race_result rr
  JOIN race r ON r.race_id = rr.race_id
       AND r.status = 'finalized'
  JOIN v_cost_cap_status c
       ON c.season_id = r.season_id
       AND c.team_id = rr.team_id
  LEFT JOIN points_scheme ps
         ON ps.position = rr.final_pos
  GROUP BY r.season_id, rr.team_id, c.team_name,
           c.points_deduction
) t;
-- END constructors

-- BEGIN active
-- Last 12 months, after the last served ban
CREATE VIEW v_driver_active_points AS
SELECT d.driver_id, d.name AS driver_name,
       COALESCE(SUM(p.penalty_points), 0)
         AS active_points
FROM driver d
LEFT JOIN (
  SELECT p2.driver_id,
         MAX(b.served_on) AS last_served
  FROM driver_ban b
  JOIN penalty p2 ON p2.penalty_id = b.penalty_id
  WHERE b.status = 'served'
  GROUP BY p2.driver_id
) s ON s.driver_id = d.driver_id
LEFT JOIN penalty p
       ON p.driver_id = d.driver_id
      AND p.issued_at > NOW() - INTERVAL 12 MONTH
      AND (s.last_served IS NULL
           OR p.issued_at > s.last_served)
GROUP BY d.driver_id, d.name;
-- END active

-- BEGIN daily
CREATE VIEW v_team_daily_expense AS
SELECT team_id, expense_date,
       SUM(amount) AS total_amount
FROM expense
GROUP BY team_id, expense_date;
-- END daily

-- BEGIN monthly
CREATE VIEW v_team_monthly_expense AS
SELECT team_id,
       YEAR(expense_date) AS expense_year,
       MONTH(expense_date) AS expense_month,
       SUM(amount) AS total_amount
FROM expense
GROUP BY team_id, YEAR(expense_date),
         MONTH(expense_date);
-- END monthly

-- BEGIN annual
CREATE VIEW v_team_annual_expense AS
SELECT team_id,
       YEAR(expense_date) AS expense_year,
       SUM(amount) AS total_amount
FROM expense
GROUP BY team_id, YEAR(expense_date);
-- END annual

-- BEGIN fastest
-- Equal times are all shown
CREATE VIEW v_fastest_laps AS
SELECT race_id, driver_id, lap_no, lap_time_ms
FROM (
  SELECT race_id, driver_id, lap_no, lap_time_ms,
         RANK() OVER (
           PARTITION BY race_id
           ORDER BY lap_time_ms) AS rk
  FROM lap
) x
WHERE rk = 1;
-- END fastest

-- BEGIN pitstops
CREATE VIEW v_avg_pit_stop_by_team AS
SELECT r.season_id, rr.team_id,
       COUNT(*) AS pit_stops,
       AVG(l.pit_duration_ms) AS avg_pit_ms
FROM lap l
JOIN race_result rr
     ON rr.race_id = l.race_id
     AND rr.driver_id = l.driver_id
JOIN race r ON r.race_id = l.race_id
WHERE l.pit_duration_ms IS NOT NULL
GROUP BY r.season_id, rr.team_id;
-- END pitstops

-- BEGIN teammates
-- One row per pair of teammates in each race
CREATE VIEW v_teammate_comparison AS
SELECT a.race_id, a.team_id,
       a.driver_id AS driver_a,
       b.driver_id AS driver_b,
       a.final_pos AS final_pos_a,
       b.final_pos AS final_pos_b,
       a.quali_time_ms - b.quali_time_ms
         AS quali_gap_ms
FROM race_result a
JOIN race_result b
     ON b.race_id = a.race_id
     AND b.team_id = a.team_id
     AND b.driver_id > a.driver_id
JOIN race r ON r.race_id = a.race_id
     AND r.status = 'finalized';
-- END teammates
