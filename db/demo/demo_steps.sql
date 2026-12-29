-- Live demo, database part; paste one step at a time
USE rlms;
SET @app_user_id = 2;

-- 1. Cao Minh Khoa has 10 active points
SELECT * FROM v_driver_active_points WHERE driver_id = 3;

-- 2. Two more points: the ban is created for race 30
CALL sp_record_penalty(29, 3, 2, 'Causing a collision', 5, 2, FALSE, @p, @b);
SELECT * FROM driver_ban WHERE ban_id = @b;

-- 3. A result for the banned driver is rejected
INSERT INTO race_result (race_id, driver_id, team_id, status) VALUES (30, 3, 2, 'dns');

-- 4. Finalize race 29
CALL sp_finalize_race(29);
SELECT final_pos, driver_id FROM race_result WHERE race_id = 29 AND final_pos <= 5 ORDER BY final_pos;

-- 5. The audit log recorded it and cannot be deleted
SELECT log_id, app_user_id, table_name, action, row_pk FROM audit_log ORDER BY log_id DESC LIMIT 5;
DELETE FROM audit_log;
