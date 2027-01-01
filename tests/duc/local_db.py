# Database test dependencies
from contextlib import contextmanager
from pathlib import Path
import os
import secrets
import subprocess
import time

import pymysql

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "docs" / "evidence" / "duc"
EVIDENCE.mkdir(exist_ok=True, parents=True)


# Docker commands
def docker(*args, **kwargs):
	return subprocess.run(["docker", *args], check=True, stdout=subprocess.PIPE, **kwargs).stdout.decode().strip()


# Temporary MySQL database
@contextmanager
def database():
	secret = secrets.token_hex(24)
	cid = docker("run", "--rm", "-d", "-p", "127.0.0.1::3306", "-e", "MYSQL_ROOT_PASSWORD",
					"mysql:8.4", env=dict(os.environ, MYSQL_ROOT_PASSWORD=secret))
	try:
		port = int(docker("port", cid, "3306/tcp").split(":")[-1])

		def connect(**opts):
			return pymysql.connect(host="127.0.0.1", port=port, user="root", password=secret,
									connect_timeout=4, autocommit=True, charset="utf8mb4", **opts)

		for attempt in range(90):
			try:
				with connect() as con, con.cursor() as c:
					c.execute("SELECT VERSION()")
					version = c.fetchone()[0]
					assert version.startswith("8.4."), version
					print("MySQL", version, flush=True)
				break
			except (pymysql.Error, OSError):
				if attempt == 89:
					raise
				time.sleep(1)

		# SQL installation
		def load(file):
			docker("exec", "-i", "-e", "MYSQL_PWD", cid, "mysql", "-uroot", "--show-warnings",
					input=(ROOT / "db" / file).read_bytes(), env=dict(os.environ, MYSQL_PWD=secret))

		for filename in ("01_schema.sql", "02_indexes.sql", "03_views.sql", "04_routines.sql",
							"05_triggers.sql", "tests/fixture.sql", "07_audit.sql"):
			load(filename)
		# Accounts of the real application
		for role in ("AUTH", "PUBLIC", "STEWARD", "MANAGER", "ADMIN"):
			os.environ["RLMS_" + role + "_PASSWORD"] = secrets.token_hex(12)
		os.environ.update(DB_HOST="127.0.0.1", DB_PORT=str(port), SECRET_KEY=secrets.token_hex(24))
		names = [name for name in os.environ if name.startswith("RLMS_") and name.endswith("_PASSWORD")]
		docker("exec", "-i", *[part for name in names for part in ("-e", name)], cid, "bash",
				input=(ROOT / "db/08_roles.sh").read_bytes())
		print("Schema, indexes, views, procedures, triggers, fixture, audit and roles loaded.", flush=True)
		yield lambda **opts: connect(database="rlms", **opts)
	finally:
		docker("stop", "--time", "5", cid)
