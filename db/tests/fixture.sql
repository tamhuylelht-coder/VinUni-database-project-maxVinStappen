USE rlms;

-- Seasons
INSERT INTO season VALUES (1, 2026, '2026-01-01', '2026-12-31', 1000000);

-- Tracks
INSERT INTO track VALUES (1,'T1','VN',5,50),(2,'T2','VN',5,50),(3,'T3','VN',5,50),(4,'T4','VN',5,50);

-- Teams
INSERT INTO team VALUES (1,'Red','VN',2000),(2,'Blue','VN',2001);

-- Drivers
INSERT INTO driver VALUES (1,'A','VN','2000-01-01','L1'),(2,'B','VN','2000-01-01','L2'),
	(3,'C','VN','2000-01-01','L3');

-- Championship points
INSERT INTO points_scheme VALUES (1,25),(2,18),(3,15);

-- User accounts
INSERT INTO app_user (user_id, username, password_hash, role) VALUES (1,'stew','x','steward');

-- Races
INSERT INTO race (race_id, season_id, track_id, round_no, race_date, status) VALUES
	(1,1,1,1,'2026-03-01','completed'),(2,1,2,2,'2026-04-01','scheduled'),
	(3,1,3,3,'2026-05-01','scheduled');

-- Race results
INSERT INTO race_result (race_id, driver_id, team_id, grid_pos, laps_completed, total_time_ms, status)
VALUES (1,1,1,1,50,5000000,'finished'),(1,2,1,2,50,5001000,'finished');
