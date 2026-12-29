USE rlms;

DELIMITER //

-- Contract validation
CREATE TRIGGER trg_contract_bi BEFORE INSERT ON contract
FOR EACH ROW
BEGIN
	DECLARE v_lock INT;
	DECLARE v_end DATE;
	SET v_end = COALESCE(NEW.end_date, '9999-12-31');
	SELECT driver_id INTO v_lock FROM driver WHERE driver_id = NEW.driver_id FOR UPDATE;
	SELECT team_id INTO v_lock FROM team WHERE team_id = NEW.team_id FOR UPDATE;

	IF EXISTS (
		SELECT 1 FROM contract
		WHERE driver_id = NEW.driver_id
			AND start_date <= v_end
			AND COALESCE(end_date, '9999-12-31') >= NEW.start_date
		FOR SHARE
	) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This driver already has a contract in that period';
	END IF;

	IF NEW.role = 'race' AND EXISTS (
		SELECT 1
		FROM (
			SELECT NEW.start_date AS d
			UNION
			(SELECT start_date FROM contract
			WHERE team_id = NEW.team_id AND role = 'race'
				AND start_date > NEW.start_date AND start_date <= v_end
			FOR SHARE)
		) AS days
		JOIN contract c ON c.team_id = NEW.team_id AND c.role = 'race'
			AND days.d BETWEEN c.start_date AND COALESCE(c.end_date, '9999-12-31')
		GROUP BY days.d
		HAVING COUNT(*) >= 2
		FOR SHARE
	) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This team already has two race drivers in that period';
	END IF;
END//

CREATE TRIGGER trg_contract_bu BEFORE UPDATE ON contract
FOR EACH ROW
BEGIN
	DECLARE v_lock INT;
	DECLARE v_end DATE;
	SET v_end = COALESCE(NEW.end_date, '9999-12-31');
	SELECT driver_id INTO v_lock FROM driver WHERE driver_id = NEW.driver_id FOR UPDATE;
	SELECT team_id INTO v_lock FROM team WHERE team_id = NEW.team_id FOR UPDATE;

	IF EXISTS (
		SELECT 1 FROM contract
		WHERE driver_id = NEW.driver_id
			AND contract_id <> OLD.contract_id
			AND start_date <= v_end
			AND COALESCE(end_date, '9999-12-31') >= NEW.start_date
		FOR SHARE
	) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This driver already has a contract in that period';
	END IF;

	IF NEW.role = 'race' AND EXISTS (
		SELECT 1
		FROM (
			SELECT NEW.start_date AS d
			UNION
			(SELECT start_date FROM contract
			WHERE team_id = NEW.team_id AND role = 'race'
				AND contract_id <> OLD.contract_id
				AND start_date > NEW.start_date AND start_date <= v_end
			FOR SHARE)
		) AS days
		JOIN contract c ON c.team_id = NEW.team_id AND c.role = 'race'
			AND c.contract_id <> OLD.contract_id
			AND days.d BETWEEN c.start_date AND COALESCE(c.end_date, '9999-12-31')
		GROUP BY days.d
		HAVING COUNT(*) >= 2
		FOR SHARE
	) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This team already has two race drivers in that period';
	END IF;
END//

-- Race result restrictions
CREATE TRIGGER trg_result_bi BEFORE INSERT ON race_result
FOR EACH ROW
BEGIN
	IF EXISTS (SELECT 1 FROM race WHERE race_id = NEW.race_id AND status = 'finalized' FOR SHARE) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This race is finalized and cannot be changed';
	END IF;
	IF EXISTS (
		SELECT 1 FROM driver_ban b JOIN penalty p ON p.penalty_id = b.penalty_id
		WHERE b.banned_race_id = NEW.race_id AND p.driver_id = NEW.driver_id
		FOR SHARE
	) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This driver is banned from this race';
	END IF;
END//

CREATE TRIGGER trg_result_bu BEFORE UPDATE ON race_result
FOR EACH ROW
BEGIN
	IF EXISTS (SELECT 1 FROM race WHERE race_id = OLD.race_id AND status = 'finalized' FOR SHARE)
		OR EXISTS (SELECT 1 FROM race WHERE race_id = NEW.race_id AND status = 'finalized' FOR SHARE) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This race is finalized and cannot be changed';
	END IF;
	IF EXISTS (
		SELECT 1 FROM driver_ban b JOIN penalty p ON p.penalty_id = b.penalty_id
		WHERE b.banned_race_id = NEW.race_id AND p.driver_id = NEW.driver_id
		FOR SHARE
	) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This driver is banned from this race';
	END IF;
END//

CREATE TRIGGER trg_result_bd BEFORE DELETE ON race_result
FOR EACH ROW
BEGIN
	IF EXISTS (SELECT 1 FROM race WHERE race_id = OLD.race_id AND status = 'finalized' FOR SHARE) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This race is finalized and cannot be changed';
	END IF;
END//

-- Penalty restrictions
CREATE TRIGGER trg_penalty_bi BEFORE INSERT ON penalty
FOR EACH ROW
BEGIN
	IF EXISTS (SELECT 1 FROM race WHERE race_id = NEW.race_id AND status = 'finalized' FOR SHARE) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This race is finalized and cannot be changed';
	END IF;
END//

CREATE TRIGGER trg_penalty_bu BEFORE UPDATE ON penalty
FOR EACH ROW
BEGIN
	IF EXISTS (SELECT 1 FROM race WHERE race_id = OLD.race_id AND status = 'finalized' FOR SHARE)
		OR EXISTS (SELECT 1 FROM race WHERE race_id = NEW.race_id AND status = 'finalized' FOR SHARE) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This race is finalized and cannot be changed';
	END IF;
END//

CREATE TRIGGER trg_penalty_bd BEFORE DELETE ON penalty
FOR EACH ROW
BEGIN
	IF EXISTS (SELECT 1 FROM race WHERE race_id = OLD.race_id AND status = 'finalized' FOR SHARE) THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This race is finalized and cannot be changed';
	END IF;
END//

-- Finalized race protection
CREATE TRIGGER trg_race_bu BEFORE UPDATE ON race
FOR EACH ROW
BEGIN
	IF OLD.status = 'finalized' THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This race is finalized and cannot be changed';
	END IF;
END//

CREATE TRIGGER trg_race_bd BEFORE DELETE ON race
FOR EACH ROW
BEGIN
	IF OLD.status = 'finalized' THEN
		SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This race is finalized and cannot be changed';
	END IF;
END//

DELIMITER ;
