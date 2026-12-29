USE rlms;

DELIMITER //

-- Race scheduling
CREATE PROCEDURE sp_schedule_race(
	IN p_season INT, IN p_track INT, IN p_round SMALLINT, IN p_date DATE,
	OUT p_race_id INT
)
BEGIN
	DECLARE v_start, v_end DATE;
	DECLARE EXIT HANDLER FOR SQLEXCEPTION
	BEGIN
		ROLLBACK;
		RESIGNAL;
	END;
	START TRANSACTION;
	SELECT start_date, end_date INTO v_start, v_end
	FROM season WHERE season_id = p_season FOR UPDATE;
	IF v_start IS NULL OR p_date IS NULL OR p_date NOT BETWEEN v_start AND v_end THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'The race date is outside the season';
	ELSEIF EXISTS (SELECT 1 FROM race WHERE season_id = p_season AND round_no = p_round) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This round number is already used';
	ELSEIF EXISTS (SELECT 1 FROM race WHERE season_id = p_season AND track_id = p_track) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This track is already used this season';
	ELSEIF EXISTS (SELECT 1 FROM race WHERE season_id = p_season AND race_date = p_date) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'There is already a race on this date';
	END IF;
	INSERT INTO race(season_id, track_id, round_no, race_date, status)
	VALUES (p_season, p_track, p_round, p_date, 'scheduled');
	SET p_race_id = LAST_INSERT_ID();
	COMMIT;
END//

-- Penalties and bans
CREATE PROCEDURE sp_record_penalty(
	IN p_race INT, IN p_driver INT, IN p_user INT, IN p_text VARCHAR(255),
	IN p_time_s SMALLINT, IN p_points TINYINT, IN p_dsq BOOLEAN,
	OUT p_penalty_id INT, OUT p_ban_id INT
)
BEGIN
	DECLARE v_date DATE;
	DECLARE v_driver, v_points, v_next INT;
	DECLARE EXIT HANDLER FOR SQLEXCEPTION
	BEGIN
		ROLLBACK;
		RESIGNAL;
	END;
	START TRANSACTION;
	SELECT race_date INTO v_date FROM race WHERE race_id = p_race FOR UPDATE;
	SELECT driver_id INTO v_driver FROM driver WHERE driver_id = p_driver FOR UPDATE;
	IF NOT EXISTS (SELECT 1 FROM race_result WHERE race_id = p_race AND driver_id = p_driver) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This driver has no result in this race';
	END IF;
	INSERT INTO penalty(race_id, driver_id, issued_by, description,
		time_penalty_s, penalty_points, is_dsq)
	VALUES (p_race, p_driver, p_user, p_text, p_time_s, p_points, p_dsq);
	SET p_penalty_id = LAST_INSERT_ID();
	SET p_ban_id = NULL;
	SELECT active_points INTO v_points FROM v_driver_active_points WHERE driver_id = p_driver;

	IF v_points >= 12 AND NOT EXISTS (
		SELECT 1 FROM driver_ban b JOIN penalty p ON b.penalty_id = p.penalty_id
		WHERE p.driver_id = p_driver AND b.status = 'scheduled'
	) THEN
		SELECT r.race_id INTO v_next FROM race r
		WHERE r.race_date > v_date AND r.status <> 'finalized'
			AND NOT EXISTS (
				SELECT 1 FROM race_result rr
				WHERE rr.race_id = r.race_id AND rr.driver_id = p_driver FOR SHARE
			)
		ORDER BY r.race_date, r.race_id LIMIT 1 FOR UPDATE;
		IF v_next IS NULL THEN
			SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'No later race is scheduled, so the ban cannot be set';
		END IF;
		INSERT INTO driver_ban(penalty_id, banned_race_id) VALUES (p_penalty_id, v_next);
		SET p_ban_id = LAST_INSERT_ID();
	END IF;
	COMMIT;
END//

-- Race finalization
CREATE PROCEDURE sp_finalize_race(IN p_race INT)
BEGIN
	DECLARE v_status VARCHAR(16);
	DECLARE EXIT HANDLER FOR SQLEXCEPTION
	BEGIN
		ROLLBACK;
		DROP TEMPORARY TABLE IF EXISTS tmp_rlms_positions;
		RESIGNAL;
	END;
	START TRANSACTION;
	SELECT status INTO v_status FROM race WHERE race_id = p_race FOR UPDATE;
	IF v_status IS NULL OR v_status <> 'completed' THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only a completed race can be finalized';
	END IF;
	IF NOT EXISTS (SELECT 1 FROM race_result WHERE race_id = p_race) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This race has no results';
	END IF;
	CREATE TEMPORARY TABLE tmp_rlms_positions AS
		SELECT driver_id, provisional_pos
		FROM v_race_classification WHERE race_id = p_race;
	UPDATE race_result rr JOIN tmp_rlms_positions t ON t.driver_id = rr.driver_id
	SET rr.final_pos = t.provisional_pos WHERE rr.race_id = p_race;
	DROP TEMPORARY TABLE tmp_rlms_positions;
	UPDATE driver_ban SET status = 'served', served_on = NOW()
	WHERE banned_race_id = p_race AND status = 'scheduled';
	UPDATE race SET status = 'finalized' WHERE race_id = p_race;
	COMMIT;
END//

DELIMITER ;
