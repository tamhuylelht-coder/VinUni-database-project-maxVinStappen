USE rlms;

DELIMITER //

-- Race result audit
CREATE TRIGGER trg_audit_race_result_ai AFTER INSERT ON race_result
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'race_result', 'INSERT',
		CONCAT('race_id=', NEW.race_id, ',driver_id=', NEW.driver_id),
		NULL,
		JSON_OBJECT(
			'race_id', NEW.race_id,
			'driver_id', NEW.driver_id,
			'team_id', NEW.team_id,
			'quali_time_ms', NEW.quali_time_ms,
			'quali_pos', NEW.quali_pos,
			'grid_pos', NEW.grid_pos,
			'laps_completed', NEW.laps_completed,
			'total_time_ms', NEW.total_time_ms,
			'status', NEW.status,
			'final_pos', NEW.final_pos
		)
	);
END//

CREATE TRIGGER trg_audit_race_result_au AFTER UPDATE ON race_result
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'race_result', 'UPDATE',
		CONCAT('race_id=', NEW.race_id, ',driver_id=', NEW.driver_id),
		JSON_OBJECT(
			'race_id', OLD.race_id,
			'driver_id', OLD.driver_id,
			'team_id', OLD.team_id,
			'quali_time_ms', OLD.quali_time_ms,
			'quali_pos', OLD.quali_pos,
			'grid_pos', OLD.grid_pos,
			'laps_completed', OLD.laps_completed,
			'total_time_ms', OLD.total_time_ms,
			'status', OLD.status,
			'final_pos', OLD.final_pos
		),
		JSON_OBJECT(
			'race_id', NEW.race_id,
			'driver_id', NEW.driver_id,
			'team_id', NEW.team_id,
			'quali_time_ms', NEW.quali_time_ms,
			'quali_pos', NEW.quali_pos,
			'grid_pos', NEW.grid_pos,
			'laps_completed', NEW.laps_completed,
			'total_time_ms', NEW.total_time_ms,
			'status', NEW.status,
			'final_pos', NEW.final_pos
		)
	);
END//

CREATE TRIGGER trg_audit_race_result_ad AFTER DELETE ON race_result
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'race_result', 'DELETE',
		CONCAT('race_id=', OLD.race_id, ',driver_id=', OLD.driver_id),
		JSON_OBJECT(
			'race_id', OLD.race_id,
			'driver_id', OLD.driver_id,
			'team_id', OLD.team_id,
			'quali_time_ms', OLD.quali_time_ms,
			'quali_pos', OLD.quali_pos,
			'grid_pos', OLD.grid_pos,
			'laps_completed', OLD.laps_completed,
			'total_time_ms', OLD.total_time_ms,
			'status', OLD.status,
			'final_pos', OLD.final_pos
		),
		NULL
	);
END//

-- Penalty audit
CREATE TRIGGER trg_audit_penalty_ai AFTER INSERT ON penalty
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'penalty', 'INSERT',
		CONCAT('penalty_id=', NEW.penalty_id),
		NULL,
		JSON_OBJECT(
			'penalty_id', NEW.penalty_id,
			'race_id', NEW.race_id,
			'driver_id', NEW.driver_id,
			'issued_by', NEW.issued_by,
			'description', NEW.description,
			'time_penalty_s', NEW.time_penalty_s,
			'penalty_points', NEW.penalty_points,
			'is_dsq', NEW.is_dsq,
			'issued_at', NEW.issued_at
		)
	);
END//

CREATE TRIGGER trg_audit_penalty_au AFTER UPDATE ON penalty
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'penalty', 'UPDATE',
		CONCAT('penalty_id=', NEW.penalty_id),
		JSON_OBJECT(
			'penalty_id', OLD.penalty_id,
			'race_id', OLD.race_id,
			'driver_id', OLD.driver_id,
			'issued_by', OLD.issued_by,
			'description', OLD.description,
			'time_penalty_s', OLD.time_penalty_s,
			'penalty_points', OLD.penalty_points,
			'is_dsq', OLD.is_dsq,
			'issued_at', OLD.issued_at
		),
		JSON_OBJECT(
			'penalty_id', NEW.penalty_id,
			'race_id', NEW.race_id,
			'driver_id', NEW.driver_id,
			'issued_by', NEW.issued_by,
			'description', NEW.description,
			'time_penalty_s', NEW.time_penalty_s,
			'penalty_points', NEW.penalty_points,
			'is_dsq', NEW.is_dsq,
			'issued_at', NEW.issued_at
		)
	);
END//

CREATE TRIGGER trg_audit_penalty_ad AFTER DELETE ON penalty
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'penalty', 'DELETE',
		CONCAT('penalty_id=', OLD.penalty_id),
		JSON_OBJECT(
			'penalty_id', OLD.penalty_id,
			'race_id', OLD.race_id,
			'driver_id', OLD.driver_id,
			'issued_by', OLD.issued_by,
			'description', OLD.description,
			'time_penalty_s', OLD.time_penalty_s,
			'penalty_points', OLD.penalty_points,
			'is_dsq', OLD.is_dsq,
			'issued_at', OLD.issued_at
		),
		NULL
	);
END//

-- Contract audit
CREATE TRIGGER trg_audit_contract_ai AFTER INSERT ON contract
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'contract', 'INSERT',
		CONCAT('contract_id=', NEW.contract_id),
		NULL,
		JSON_OBJECT(
			'contract_id', NEW.contract_id,
			'driver_id', NEW.driver_id,
			'team_id', NEW.team_id,
			'role', NEW.role,
			'salary', NEW.salary,
			'start_date', NEW.start_date,
			'end_date', NEW.end_date
		)
	);
END//

CREATE TRIGGER trg_audit_contract_au AFTER UPDATE ON contract
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'contract', 'UPDATE',
		CONCAT('contract_id=', NEW.contract_id),
		JSON_OBJECT(
			'contract_id', OLD.contract_id,
			'driver_id', OLD.driver_id,
			'team_id', OLD.team_id,
			'role', OLD.role,
			'salary', OLD.salary,
			'start_date', OLD.start_date,
			'end_date', OLD.end_date
		),
		JSON_OBJECT(
			'contract_id', NEW.contract_id,
			'driver_id', NEW.driver_id,
			'team_id', NEW.team_id,
			'role', NEW.role,
			'salary', NEW.salary,
			'start_date', NEW.start_date,
			'end_date', NEW.end_date
		)
	);
END//

CREATE TRIGGER trg_audit_contract_ad AFTER DELETE ON contract
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'contract', 'DELETE',
		CONCAT('contract_id=', OLD.contract_id),
		JSON_OBJECT(
			'contract_id', OLD.contract_id,
			'driver_id', OLD.driver_id,
			'team_id', OLD.team_id,
			'role', OLD.role,
			'salary', OLD.salary,
			'start_date', OLD.start_date,
			'end_date', OLD.end_date
		),
		NULL
	);
END//

-- Expense audit
CREATE TRIGGER trg_audit_expense_ai AFTER INSERT ON expense
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'expense', 'INSERT',
		CONCAT('expense_id=', NEW.expense_id),
		NULL,
		JSON_OBJECT(
			'expense_id', NEW.expense_id,
			'team_id', NEW.team_id,
			'season_id', NEW.season_id,
			'category', NEW.category,
			'amount', NEW.amount,
			'expense_date', NEW.expense_date,
			'description', NEW.description
		)
	);
END//

CREATE TRIGGER trg_audit_expense_au AFTER UPDATE ON expense
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'expense', 'UPDATE',
		CONCAT('expense_id=', NEW.expense_id),
		JSON_OBJECT(
			'expense_id', OLD.expense_id,
			'team_id', OLD.team_id,
			'season_id', OLD.season_id,
			'category', OLD.category,
			'amount', OLD.amount,
			'expense_date', OLD.expense_date,
			'description', OLD.description
		),
		JSON_OBJECT(
			'expense_id', NEW.expense_id,
			'team_id', NEW.team_id,
			'season_id', NEW.season_id,
			'category', NEW.category,
			'amount', NEW.amount,
			'expense_date', NEW.expense_date,
			'description', NEW.description
		)
	);
END//

CREATE TRIGGER trg_audit_expense_ad AFTER DELETE ON expense
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'expense', 'DELETE',
		CONCAT('expense_id=', OLD.expense_id),
		JSON_OBJECT(
			'expense_id', OLD.expense_id,
			'team_id', OLD.team_id,
			'season_id', OLD.season_id,
			'category', OLD.category,
			'amount', OLD.amount,
			'expense_date', OLD.expense_date,
			'description', OLD.description
		),
		NULL
	);
END//

-- User account audit
CREATE TRIGGER trg_audit_app_user_ai AFTER INSERT ON app_user
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'app_user', 'INSERT',
		CONCAT('user_id=', NEW.user_id),
		NULL,
		JSON_OBJECT(
			'user_id', NEW.user_id,
			'username', NEW.username,
			'role', NEW.role,
			'team_id', NEW.team_id,
			'created_at', NEW.created_at
		)
	);
END//

CREATE TRIGGER trg_audit_app_user_au AFTER UPDATE ON app_user
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'app_user', 'UPDATE',
		CONCAT('user_id=', NEW.user_id),
		JSON_OBJECT(
			'user_id', OLD.user_id,
			'username', OLD.username,
			'role', OLD.role,
			'team_id', OLD.team_id,
			'created_at', OLD.created_at
		),
		JSON_OBJECT(
			'user_id', NEW.user_id,
			'username', NEW.username,
			'role', NEW.role,
			'team_id', NEW.team_id,
			'created_at', NEW.created_at
		)
	);
END//

CREATE TRIGGER trg_audit_app_user_ad AFTER DELETE ON app_user
FOR EACH ROW
BEGIN
	INSERT INTO audit_log(app_user_id, db_account, table_name, action, row_pk, old_values, new_values)
	VALUES (@app_user_id, USER(), 'app_user', 'DELETE',
		CONCAT('user_id=', OLD.user_id),
		JSON_OBJECT(
			'user_id', OLD.user_id,
			'username', OLD.username,
			'role', OLD.role,
			'team_id', OLD.team_id,
			'created_at', OLD.created_at
		),
		NULL
	);
END//

-- Audit log protection
CREATE TRIGGER trg_audit_log_bu BEFORE UPDATE ON audit_log
FOR EACH ROW
BEGIN
	SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'The audit log cannot be changed';
END//

CREATE TRIGGER trg_audit_log_bd BEFORE DELETE ON audit_log
FOR EACH ROW
BEGIN
	SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'The audit log cannot be changed';
END//

DELIMITER ;
