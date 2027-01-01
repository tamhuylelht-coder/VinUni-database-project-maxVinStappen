import mysql.connector
import pytest


# The statement must fail with this exact message from a trigger or procedure
def assert_rejected(cursor, sql, message):
	with pytest.raises(mysql.connector.Error) as error:
		cursor.execute(sql)
	assert (error.value.errno, error.value.msg) == (1644, message)


CONTRACT = "INSERT INTO contract (driver_id, team_id, role, start_date, end_date) VALUES "
RESULT = "INSERT INTO race_result (race_id, driver_id, team_id, status) VALUES "
EXPENSE = "INSERT INTO expense (team_id, season_id, category, amount, expense_date) VALUES "
LOCKED = "This race is finalized and cannot be changed"


# Run a query and return every row
def rows(cursor, sql):
	cursor.execute(sql)
	return cursor.fetchall()


def test_t1_overlapping_contract_is_rejected(cursor):
	insert = "INSERT INTO contract (driver_id, team_id, role, start_date, end_date) VALUES "
	cursor.execute(insert + "(1, 1, 'race', '2026-01-01', '2026-06-30')")
	assert_rejected(cursor, insert + "(1, 2, 'race', '2026-06-01', NULL)",
		"This driver already has a contract in that period")


def test_t2_third_race_driver_is_rejected(cursor):
	cursor.execute(CONTRACT + "(1, 1, 'race', '2026-01-01', NULL), (2, 1, 'race', '2026-01-01', NULL)")
	assert_rejected(cursor, CONTRACT + "(3, 1, 'race', '2026-01-01', NULL)",
		"This team already has two race drivers in that period")


def test_t3_reserve_driver_in_full_team_is_accepted(cursor):
	cursor.execute(CONTRACT + "(1, 1, 'race', '2026-01-01', NULL), (2, 1, 'race', '2026-01-01', NULL)")
	cursor.execute(CONTRACT + "(3, 1, 'reserve', '2026-01-01', NULL)")
	assert rows(cursor, "SELECT COUNT(*) FROM contract WHERE team_id = 1") == [(3,)]


# Each case repeats one value of race 1: round 1, track 1 or 2026-03-01
@pytest.mark.parametrize("values, message", [
	("1, 4, 1, '2026-06-01'", "This round number is already used"),
	("1, 1, 4, '2026-06-01'", "This track is already used this season"),
	("1, 4, 4, '2026-03-01'", "There is already a race on this date"),
])
def test_t4_repeated_round_track_or_date_is_rejected(cursor, values, message):
	assert_rejected(cursor, f"CALL sp_schedule_race({values}, @race)", message)


def test_t5_twelve_points_bans_next_race(cursor):
	cursor.execute("CALL sp_record_penalty(1, 1, 1, 'test', 0, 12, FALSE, @penalty, @ban)")
	cursor.execute("SELECT p.driver_id, b.banned_race_id FROM driver_ban b "
		"JOIN penalty p USING (penalty_id) WHERE b.ban_id = @ban")
	assert cursor.fetchall() == [(1, 2)]


def test_t6_result_for_banned_driver_is_rejected(cursor):
	cursor.execute("CALL sp_record_penalty(1, 1, 1, 'test', 0, 12, FALSE, @penalty, @ban)")
	assert_rejected(cursor, RESULT + "(2, 1, 1, 'dnf')", "This driver is banned from this race")


def test_t7_finalizing_scheduled_race_is_rejected(cursor):
	assert_rejected(cursor, "CALL sp_finalize_race(2)", "Only a completed race can be finalized")


def test_t8_time_penalty_changes_finishing_order(cursor):
	# Driver 1 is 1 second ahead of driver 2, then gets 5 seconds
	cursor.execute("CALL sp_record_penalty(1, 1, 1, 'test', 5, 0, FALSE, @penalty, @ban)")
	cursor.execute("CALL sp_finalize_race(1)")
	assert rows(cursor, "SELECT driver_id, final_pos FROM race_result "
		"WHERE race_id = 1 ORDER BY final_pos") == [(2, 1), (1, 2)]


@pytest.mark.parametrize("sql", [
	"UPDATE race_result SET grid_pos = 3 WHERE race_id = 1",
	"DELETE FROM race_result WHERE race_id = 1",
	"UPDATE penalty SET time_penalty_s = 10 WHERE race_id = 1",
	"DELETE FROM penalty WHERE race_id = 1",
])
def test_t9_finalized_result_or_penalty_cannot_change(cursor, sql):
	cursor.execute("CALL sp_record_penalty(1, 1, 1, 'test', 5, 0, FALSE, @penalty, @ban)")
	cursor.execute("CALL sp_finalize_race(1)")
	assert_rejected(cursor, sql, LOCKED)


def test_t10_standings_count_only_finalized_races(cursor):
	standings = "SELECT driver_id, total_points FROM v_driver_standings ORDER BY standing"
	# Race 1 has results but is only completed
	assert rows(cursor, standings) == []
	cursor.execute("CALL sp_finalize_race(1)")
	assert rows(cursor, standings) == [(1, 25), (2, 18)]


# The cap of the test season is 1,000,000
@pytest.mark.parametrize("spent, deduction", [
	("1000000.00", 0),
	("1050000.00", 10),
	("1050000.01", 25),
])
def test_t11_cost_cap_deduction(cursor, spent, deduction):
	cursor.execute(EXPENSE + f"(1, 1, 'staff', {spent}, '2026-03-01')")
	assert rows(cursor, "SELECT points_deduction FROM v_cost_cap_status "
		"WHERE team_id = 1 AND season_id = 1") == [(deduction,)]


def test_t12_expense_changes_are_audited(cursor):
	cursor.execute(EXPENSE + "(1, 1, 'staff', 100, '2026-03-01')")
	cursor.execute("UPDATE expense SET amount = 200")
	cursor.execute("DELETE FROM expense")
	assert rows(cursor, "SELECT action FROM audit_log WHERE table_name = 'expense' "
		"ORDER BY log_id") == [("INSERT",), ("UPDATE",), ("DELETE",)]


@pytest.mark.parametrize("sql", [
	"UPDATE audit_log SET action = 'DELETE'",
	"DELETE FROM audit_log",
])
def test_t13_audit_log_cannot_change(cursor, sql):
	# The log needs a row, or there is nothing to change
	cursor.execute(EXPENSE + "(1, 1, 'staff', 100, '2026-03-01')")
	assert_rejected(cursor, sql, "The audit log cannot be changed")


def test_t14_served_ban_clears_points(cursor):
	cursor.execute("CALL sp_record_penalty(1, 1, 1, 'test', 0, 12, FALSE, @penalty, @ban)")
	# Run the banned race without driver 1
	cursor.execute(RESULT + "(2, 2, 1, 'dnf')")
	cursor.execute("UPDATE race SET status = 'completed' WHERE race_id = 2")
	cursor.execute("CALL sp_finalize_race(2)")
	assert rows(cursor, "SELECT status FROM driver_ban") == [("served",)]
	assert rows(cursor, "SELECT active_points FROM v_driver_active_points WHERE driver_id = 1") == [(0,)]


def test_t15_points_expire_after_12_months(cursor):
	penalty = ("INSERT INTO penalty (race_id, driver_id, issued_by, description, "
		"time_penalty_s, penalty_points, is_dsq, issued_at) VALUES (1, 1, 1, 'test', 0, ")
	cursor.execute(penalty + "5, FALSE, NOW() - INTERVAL 13 MONTH)")
	cursor.execute(penalty + "2, FALSE, NOW() - INTERVAL 11 MONTH)")
	assert rows(cursor, "SELECT active_points FROM v_driver_active_points WHERE driver_id = 1") == [(2,)]


def test_t16_disqualified_and_unfinished_drivers_get_no_position(cursor):
	# Driver 1 is disqualified, driver 2 does not finish, driver 3 finishes last on time
	cursor.execute("INSERT INTO race_result (race_id, driver_id, team_id, grid_pos, laps_completed, "
		"total_time_ms, status) VALUES (1, 3, 2, 3, 50, 5002000, 'finished')")
	cursor.execute("UPDATE race_result SET status = 'dnf' WHERE race_id = 1 AND driver_id = 2")
	cursor.execute("CALL sp_record_penalty(1, 1, 1, 'test', 0, 0, TRUE, @penalty, @ban)")
	cursor.execute("CALL sp_finalize_race(1)")
	assert rows(cursor, "SELECT driver_id, final_pos FROM race_result "
		"WHERE race_id = 1 ORDER BY driver_id") == [(1, None), (2, None), (3, 1)]


def test_t17_marketing_and_salaries_are_outside_the_cap(cursor):
	cursor.execute(EXPENSE + "(1, 1, 'marketing', 5000000, '2026-03-01'), "
		"(1, 1, 'driver_salary', 5000000, '2026-03-01'), (1, 1, 'staff', 100, '2026-03-01')")
	assert rows(cursor, "SELECT spent, points_deduction FROM v_cost_cap_status "
		"WHERE team_id = 1 AND season_id = 1") == [(100, 0)]


def test_t18_constructor_standings_subtract_the_deduction(cursor):
	# Team 1 finishes first and second, then is 5% over the cap
	cursor.execute("CALL sp_finalize_race(1)")
	cursor.execute(EXPENSE + "(1, 1, 'staff', 1050000, '2026-03-01')")
	assert rows(cursor, "SELECT team_id, race_points, points_deduction, total_points "
		"FROM v_constructor_standings WHERE season_id = 1") == [(1, 43, 10, 33)]


# An insert, update and delete on each of the other audited tables
@pytest.mark.parametrize("table, insert, change, where", [
	("race_result", RESULT + "(1, 3, 2, 'dnf')", "grid_pos = 3", "driver_id = 3"),
	("penalty", "INSERT INTO penalty (race_id, driver_id, issued_by, description) VALUES (1, 1, 1, 'test')",
		"penalty_points = 1", "driver_id = 1"),
	("contract", CONTRACT + "(1, 1, 'race', '2026-01-01', NULL)", "salary = 100", "driver_id = 1"),
	("app_user", "INSERT INTO app_user (username, password_hash, role) VALUES ('new', 'x', 'public')",
		"role = 'admin'", "username = 'new'"),
])
def test_t19_other_changes_are_audited(cursor, table, insert, change, where):
	cursor.execute(insert)
	cursor.execute(f"UPDATE {table} SET {change} WHERE {where}")
	cursor.execute(f"DELETE FROM {table} WHERE {where}")
	assert rows(cursor, f"SELECT action FROM audit_log WHERE table_name = '{table}' "
		"ORDER BY log_id") == [("INSERT",), ("UPDATE",), ("DELETE",)]
