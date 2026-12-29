# Checks db/06_seed.sql; resets the rlms database in rlms-db
import os
import subprocess
import sys
from pathlib import Path

import bcrypt

ROOT = Path(__file__).resolve().parents[2]
SEED = ROOT / "db" / "06_seed.sql"
BASE = ["docker", "exec", "-i", "rlms-db", "mysql", "-h127.0.0.1", "-uroot", "-pdevpass"]
failures = []


# Database helpers
def mysql(sql, *args, ok=True):
	p = subprocess.run(BASE + list(args), input=sql.encode("utf-8"), capture_output=True)
	err = "\n".join(l for l in p.stderr.decode().splitlines() if "password" not in l.lower())
	if ok and p.returncode:
		raise SystemExit("SQL failed: " + err)
	return p.stdout.decode(), err


def rows(sql):
	return [l.split("\t") for l in mysql(sql, "-N", "rlms")[0].splitlines()]


def check(name, good, detail=""):
	print(("PASS " if good else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
	if not good:
		failures.append(name)


# Build and load
def generate():
	subprocess.run([sys.executable, str(ROOT / "db" / "generate_seed.py")], check=True, capture_output=True)
	return SEED.read_bytes()


def load():
	mysql("DROP DATABASE IF EXISTS rlms;")
	for f in ["01_schema", "02_indexes", "03_views", "04_routines", "05_triggers", "06_seed", "07_audit"]:
		mysql((ROOT / "db" / f"{f}.sql").read_text(encoding="utf-8"))


# Generator checks; the committed file is put back
committed = SEED.read_bytes()
password = os.environ.get("DEMO_PASSWORD")
os.environ.setdefault("DEMO_PASSWORD", "temporary-check-only")
try:
	first = generate()
	check("two runs give identical output", first == generate())
	check("password is not in the file", os.environ["DEMO_PASSWORD"].encode() not in first)
	if password:
		check("committed file matches the generator", first.splitlines() == committed.splitlines())
finally:
	SEED.write_bytes(committed)

load()
check("loads on an empty database", True)

# Row counts and users
n = lambda t: int(rows(f"SELECT COUNT(*) FROM {t}")[0][0])
for table, want in [("season", 3), ("track", 10), ("team", 10), ("driver", 22), ("race", 30), ("app_user", 5)]:
	check(f"{table} has {want} rows", n(table) == want, n(table))
check("audit log starts empty", n("audit_log") == 0)

roles = rows("SELECT role, COUNT(*), COUNT(DISTINCT team_id) FROM app_user GROUP BY role ORDER BY role")
check("one public, steward, admin and two managers of two teams",
		sorted(roles) == sorted([["public", "1", "0"], ["steward", "1", "0"], ["manager", "2", "2"], ["admin", "1", "0"]]), roles)
hashes = [r[0] for r in rows("SELECT password_hash FROM app_user")]
if password:
	check("every hash matches the password", all(bcrypt.checkpw(password.encode(), h.encode()) for h in hashes))

# Contracts, dates and statuses
reserves = int(rows("SELECT COUNT(DISTINCT driver_id) FROM contract WHERE role='reserve'")[0][0])
check("two reserve drivers", reserves == 2, reserves)

bad = rows("""SELECT rr.race_id, rr.driver_id FROM race_result rr JOIN race r USING (race_id)
	WHERE NOT EXISTS (SELECT 1 FROM contract c WHERE c.driver_id=rr.driver_id AND c.team_id=rr.team_id
	AND r.race_date BETWEEN c.start_date AND COALESCE(c.end_date,'9999-12-31'))""")
check("result team matches the contract on race date", not bad, bad[:3])
bad = rows("SELECT penalty_id FROM penalty p JOIN race r USING (race_id) WHERE DATE(p.issued_at) <> r.race_date")
check("every penalty is dated on its race day", not bad, bad[:3])

status = rows("""SELECT s.year, r.status, COUNT(*) FROM race r JOIN season s USING (season_id)
	GROUP BY s.year, r.status ORDER BY 1,2""")
check("2024 and 2025 finalized, 2026 has every status",
		status == [["2024", "finalized", "10"], ["2025", "finalized", "10"], ["2026", "scheduled", "1"],
				 ["2026", "completed", "1"], ["2026", "finalized", "8"]], status)

# Bans and cost cap
ten = rows("SELECT driver_id, driver_name, active_points FROM v_driver_active_points WHERE active_points >= 8")
check("exactly one driver at 10 active points, nobody else near", [r[2] for r in ten] == ["10"], ten)
late = rows(f"""SELECT MIN(issued_at) FROM penalty WHERE driver_id={ten[0][0]} AND penalty_points>0
	AND issued_at > '2026-01-01'""")
check("those points are from late 2026", late[0][0] >= "2026-09-01", late[0][0])
served = rows("SELECT ban_id, banned_race_id FROM driver_ban WHERE status='served'")
check("history has a served ban", len(served) >= 1, served)
check("no ban is pending", not rows("SELECT ban_id FROM driver_ban WHERE status='scheduled'"))

breach = rows("""SELECT s.year, v.breach, COUNT(*) FROM v_cost_cap_status v JOIN season s USING (season_id)
	WHERE breach <> 'within_cap' GROUP BY s.year, v.breach ORDER BY 2""")
check("one minor and one material breach", sorted(r[1] for r in breach) == ["material", "minor"]
		and [r[2] for r in breach] == ["1", "1"], breach)

# Laps
bad = rows("""SELECT rr.race_id, rr.driver_id FROM race_result rr
	LEFT JOIN (SELECT race_id, driver_id, COUNT(*) n, SUM(lap_time_ms) t FROM lap GROUP BY 1,2) l USING (race_id, driver_id)
	WHERE COALESCE(l.n,0) <> COALESCE(rr.laps_completed,0)
	 OR (rr.status='finished' AND l.t <> rr.total_time_ms)""")
check("laps agree with laps_completed and total time", not bad, bad[:3])

# Standings of one race, recomputed here from raw rows (not from the view).
race = rows("""SELECT p.race_id FROM penalty p JOIN race r USING (race_id)
	WHERE r.status='finalized' AND p.time_penalty_s>0 ORDER BY p.race_id LIMIT 1""")[0][0]
raw = rows(f"""SELECT driver_id, status, COALESCE(laps_completed,0), COALESCE(total_time_ms,0), COALESCE(grid_pos,99),
	COALESCE(final_pos,0) FROM race_result WHERE race_id={race}""")
pen = {r[0]: (int(r[1]), int(r[2])) for r in rows(
	f"SELECT driver_id, SUM(time_penalty_s), MAX(is_dsq) FROM penalty WHERE race_id={race} GROUP BY driver_id")}
classified = [r for r in raw if r[1] == "finished" and not pen.get(r[0], (0, 0))[1]]
classified.sort(key=lambda r: (-int(r[2]), int(r[3]) + pen.get(r[0], (0, 0))[0] * 1000, int(r[4]), int(r[0])))
want = {r[0]: i + 1 for i, r in enumerate(classified)}
check(f"race {race} positions match an independent calculation",
		all(want.get(r[0], 0) == int(r[5]) for r in raw))

# Live demo path: penalty -> ban -> rejected result -> finalize -> audit row.
done = rows("SELECT race_id FROM race WHERE status='completed'")[0][0]
nxt = rows("SELECT race_id FROM race WHERE status='scheduled'")[0][0]
drv = ten[0][0]
out, _ = mysql(f"""SET @app_user_id=(SELECT user_id FROM app_user WHERE role='steward');
	CALL sp_record_penalty({done},{drv},@app_user_id,'demo',5,2,FALSE,@p,@b);
	SELECT banned_race_id FROM driver_ban WHERE ban_id=@b;""", "-N", "rlms")
check("demo: 2 more points ban the driver from the next race", out.split() == [nxt], out.split())
team = rows(f"SELECT team_id FROM race_result WHERE race_id={done} AND driver_id={drv}")[0][0]
_, err = mysql(f"INSERT INTO race_result(race_id,driver_id,team_id,status) VALUES ({nxt},{drv},{team},'dns');",
				"rlms", ok=False)
check("demo: banned driver's result is rejected", "banned" in err, err)
mysql(f"CALL sp_finalize_race({done});", "rlms")
check("demo: finalize writes to the audit log", n("audit_log") > 0, n("audit_log"))

load()  # leave the database freshly seeded
print(f"\n{len(failures)} failing")
sys.exit(bool(failures))
