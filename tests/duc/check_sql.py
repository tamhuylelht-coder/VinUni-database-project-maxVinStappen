# SQL test dependencies
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import json
import time

import pymysql
from local_db import database, EVIDENCE

# Test results
lines = []


def ok(message):
	lines.append("PASS  " + message)
	print(lines[-1], flush=True)


# Database checks
def run(connect):
	with connect() as con, con.cursor() as c:
		def query(sql, params=None):
			c.execute(sql, params)
			return c.fetchall()

		def one(sql):
			return query(sql)[0][0]

		def expect(sql, message):
			try:
				query(sql)
			except pymysql.MySQLError as err:
				assert err.args == (1644, message), (sql, err.args)
				ok(f"{sql} -> {message}")
			else:
				raise AssertionError(sql)

		# Installation
		ok("MySQL " + one("SELECT VERSION()") + " loaded scripts in order")
		assert one("SELECT COUNT(*) FROM information_schema.triggers WHERE trigger_schema='rlms'") == 27
		assert one("SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema='rlms'") == 3
		assert one("SELECT COUNT(*) FROM audit_log") == 0
		ok("27 triggers and 3 procedures. Audit starts empty.")

		# Contracts
		query("SET @app_user_id = 1")
		contract = "INSERT INTO contract(driver_id,team_id,role,start_date,end_date) VALUES "
		overlap = "This driver already has a contract in that period"
		full = "This team already has two race drivers in that period"
		query(contract + "(1,1,'race','2026-01-01','2026-02-01')")
		expect(contract + "(1,2,'reserve','2026-02-01',NULL)", overlap)
		query(contract + "(2,1,'race','2026-02-02',NULL)")
		query(contract + "(3,1,'race','2026-01-01',NULL)")
		query("UPDATE contract SET salary=400 WHERE driver_id=3")
		ok("Three contracts with at most two simultaneous drivers, including self-update")
		expect("UPDATE contract SET end_date=NULL WHERE driver_id=1", full)
		expect(contract + "(1,1,'race','2026-04-01',NULL)", full)
		query(contract + "(1,1,'reserve','2026-04-01',NULL)")
		expect("UPDATE contract SET start_date='2026-02-01' WHERE role='reserve'", overlap)
		expect("UPDATE contract SET role='race' WHERE role='reserve'", full)
		query("DELETE FROM contract")
		ok("Reserve accepted, update cannot turn it into a third race seat")

		# Concurrent contracts
		started = Event()

		def competing_insert():
			with connect() as peer, peer.cursor() as pc:
				peer.begin()
				pc.execute("SELECT * FROM contract")
				started.set()
				try:
					pc.execute(contract + "(3,1,'race','2026-01-01',NULL)")
				except pymysql.MySQLError as exc:
					return exc.args
				finally:
					peer.rollback()

		query(contract + "(1,1,'race','2026-01-01',NULL)")
		con.begin()
		query(contract + "(2,1,'race','2026-01-01',NULL)")
		with ThreadPoolExecutor(1) as pool:
			job = pool.submit(competing_insert)
			assert started.wait(5)
			time.sleep(.25)
			blocked = not job.done()
			con.commit()
			assert blocked and job.result(timeout=8) == (1644, full)
		ok("Concurrent third seat waits for the team lock and is rejected after commit")
		query("DELETE FROM contract")

		# Race scheduling
		sched = "CALL sp_schedule_race"
		expect(sched + "(1,1,1,'2027-01-01',@r)", "The race date is outside the season")
		expect(sched + "(1,1,1,'2026-03-01',@r)", "This round number is already used")
		expect(sched + "(1,1,4,'2026-03-01',@r)", "This track is already used this season")
		expect(sched + "(1,4,4,'2026-03-01',@r)", "There is already a race on this date")
		query(sched + "(1,4,4,'2026-12-31',@r)")
		assert one("SELECT status FROM race WHERE race_id=@r") == "scheduled"
		ok("Season end date accepted and OUT race ID returned")

		# Penalties and race locks
		call = "CALL sp_record_penalty"
		finish = "CALL sp_finalize_race"
		expect(finish + "(2)", "Only a completed race can be finalized")
		query("UPDATE race SET status='completed' WHERE race_id=4")
		expect(finish + "(4)", "This race has no results")
		expect(call + "(1,3,1,'none',0,1,0,@p,@b)", "This driver has no result in this race")
		result = "INSERT INTO race_result(race_id,driver_id,team_id,status) VALUES "
		query(result + "(4,3,2,'dnf')")
		before = one("SELECT COUNT(*) FROM audit_log")
		expect(call + "(4,3,1,'last',0,12,0,@p,@b)", "No later race is scheduled, so the ban cannot be set")
		assert one("SELECT COUNT(*) FROM penalty") == 0 and one("SELECT COUNT(*) FROM audit_log") == before
		ok("No later race rolls back both the penalty and its audit entry")
		query("DELETE FROM race_result WHERE race_id=4")
		query(call + "(1,1,1,'test',5,12,FALSE,@p,@b)")
		assert one("SELECT banned_race_id FROM driver_ban WHERE ban_id=@b AND penalty_id=@p") == 2
		ok("Fixture penalty returns matching OUT IDs and next-race ban at 12")
		query(call + "(1,1,1,'again',0,1,0,@p,@b)")
		assert one("SELECT @b") is None and one("SELECT COUNT(*) FROM driver_ban") == 1
		ok("No duplicate pending ban")
		banned = "This driver is banned from this race"
		expect(result + "(2,1,1,'dnf')", banned)
		query(result + "(2,2,1,'dnf')")
		expect("UPDATE race_result SET driver_id=1 WHERE race_id=2", banned)
		query(finish + "(1)")
		assert query("SELECT driver_id,final_pos FROM race_result WHERE race_id=1 ORDER BY final_pos") == ((2,1),(1,2))
		assert one("SELECT total_points FROM v_driver_standings WHERE driver_id=2") == 25
		ok("Final order 2 then 1, winner has 25 points")

		# Finalized race protection
		locked = "This race is finalized and cannot be changed"
		for sql in [result + "(1,3,1,'dnf')", "UPDATE race_result SET grid_pos=2 WHERE race_id=1",
					"UPDATE race_result SET race_id=3 WHERE race_id=1",
					"UPDATE race_result SET race_id=1, driver_id=3 WHERE race_id=2",
					"DELETE FROM race_result WHERE race_id=1",
					call + "(1,1,1,'late',0,1,0,@p,@b)",
					"UPDATE penalty SET race_id=3 WHERE race_id=1",
					"DELETE FROM penalty WHERE race_id=1",
					"UPDATE race SET status='completed' WHERE race_id=1", "DELETE FROM race WHERE race_id=1"]:
			expect(sql, locked)

		# Served bans and point expiry
		query("UPDATE race SET status='completed' WHERE race_id=2")
		query(finish + "(2)")
		active = "SELECT active_points FROM v_driver_active_points WHERE driver_id=1"
		assert one(active) == 0 and one("SELECT status FROM driver_ban") == "served"
		assert one("SELECT final_pos FROM race_result WHERE race_id=2") is None
		query("DO SLEEP(1)")
		query(result + "(3,1,1,'dnf'),(4,1,1,'dnf')")
		query(call + "(3,1,1,'reset',0,2,0,@p,@b)")
		assert one(active) == 2 and one("SELECT @b") is None
		ok("DNF unranked, served ban clears prior points, new points count")
		expect("UPDATE penalty SET race_id=1 WHERE race_id=3", locked)
		query("UPDATE penalty SET issued_at=NOW()-INTERVAL 13 MONTH WHERE race_id=3")
		assert one(active) == 0
		query("DELETE FROM penalty WHERE race_id=3")
		ok("Expired penalty excluded")
		query("INSERT INTO season VALUES (2,2027,'2027-01-01','2027-12-31',1000000)")
		query(sched + "(2,1,1,'2027-01-01',@r)")
		query(call + "(3,1,1,'next season',0,12,0,@p,@b)")
		assert one("SELECT banned_race_id=@r FROM driver_ban WHERE ban_id=@b") == 1
		ok("Skip a race with an existing result and issue next-season ban")
		query("INSERT INTO race_result(race_id,driver_id,team_id,laps_completed,total_time_ms,status) VALUES (3,2,1,50,5000100,'finished'),(3,3,2,50,5000400,'finished')")
		query(call + "(3,2,1,'disqualified',0,0,1,@p,@b)")
		query("UPDATE race SET status='completed' WHERE race_id=3")
		query(finish + "(3)")
		assert query("SELECT driver_id,final_pos FROM race_result WHERE race_id=3 ORDER BY driver_id") == ((1,None),(2,None),(3,1))
		ok("Finalization excludes both disqualified and non-finishing drivers")

		# Audit history
		query("INSERT INTO app_user(username,password_hash,role) VALUES ('test-public','x','public')")
		query("UPDATE app_user SET username='guest' WHERE username='test-public'")
		query("DELETE FROM app_user WHERE username='guest'")
		query("INSERT INTO expense(team_id,season_id,category,amount,expense_date) VALUES (1,1,'staff',450,'2026-04-15')")
		query("UPDATE expense SET amount=900")
		query("DELETE FROM expense")
		rows = query("SELECT table_name,action,row_pk,old_values,new_values,app_user_id,db_account=USER() FROM audit_log ORDER BY log_id")
		assert len([r for r in rows if r[0]=='expense']) == 3
		assert len({r[:2] for r in rows}) == 15
		assert rows[-2][2] == "expense_id=1" and json.loads(rows[-2][3])["amount"] == 450
		assert json.loads(rows[-2][4])["amount"] == 900
		for table, action, pk, old, new, actor, matches in rows:
			assert actor == 1 and matches and pk
			assert (old is None) == (action == "INSERT")
			assert (new is None) == (action == "DELETE")
			assert "password_hash" not in str((old,new))
			if table == "race_result":
				assert pk.startswith("race_id=") and ",driver_id=" in pk
		ok("All 15 audit events, actor, account, composite IDs, before/after JSON and redaction verified")
		for sql in ["UPDATE audit_log SET action='tamper'", "DELETE FROM audit_log"]:
			expect(sql, "The audit log cannot be changed")

		# Cost cap thresholds
		query("SET @app_user_id=NULL")
		query("INSERT INTO expense(team_id,season_id,category,amount,expense_date) VALUES (1,1,'staff',1000000,'2026-03-01'),(1,1,'marketing',50000,'2026-03-01')")
		cap="SELECT breach,points_deduction FROM v_cost_cap_status WHERE team_id=1 AND season_id=1"
		assert query(cap)==(('within_cap',0),)
		query("UPDATE expense SET amount=1050000 WHERE category='staff'")
		assert query(cap)==(('minor',10),)
		query("UPDATE expense SET amount=1050000.01 WHERE category='staff'")
		assert query(cap)==(('material',25),)
		ok("View handles excluded marketing, exact cap, 105% and material breach")
		assert one("SELECT app_user_id FROM audit_log ORDER BY log_id DESC LIMIT 1") is None
		ok("Clearing the application ID leaves the next database-only audit actor NULL")


# Entry point
if __name__ == "__main__":
	with database() as connect:
		run(connect)
	(EVIDENCE / "sql.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
	print(len(lines), "SQL checks passed")
