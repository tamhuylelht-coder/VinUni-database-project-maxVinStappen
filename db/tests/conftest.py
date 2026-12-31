import os
import secrets
import subprocess
import time
from pathlib import Path

import mysql.connector
import pytest

DB_DIR = Path(__file__).resolve().parents[1]
# Same order as a real install, with the test data in place of 06_seed.sql
SCRIPTS = ["01_schema.sql", "02_indexes.sql", "03_views.sql", "04_routines.sql",
	"05_triggers.sql", "tests/fixture.sql", "07_audit.sql"]
PASSWORD = secrets.token_hex(16)
ENV = dict(os.environ, MYSQL_ROOT_PASSWORD=PASSWORD, MYSQL_PWD=PASSWORD)


def docker(*args, data=None):
	result = subprocess.run(["docker", *args], input=data, env=ENV, check=True, capture_output=True)
	return result.stdout.decode().strip()


# One temporary MySQL container for the whole test run
@pytest.fixture(scope="session")
def server():
	container = docker("run", "--rm", "-d", "-p", "127.0.0.1::3306", "-e", "MYSQL_ROOT_PASSWORD", "mysql:8.4")
	try:
		port = int(docker("port", container, "3306/tcp").split(":")[-1])
		config = dict(host="127.0.0.1", port=port, user="root", password=PASSWORD, autocommit=True)
		for attempt in range(90):
			try:
				mysql.connector.connect(**config).close()
				break
			except mysql.connector.Error:
				time.sleep(1)
		else:
			raise RuntimeError("MySQL did not start")
		yield container, config
	finally:
		docker("stop", container)


# A freshly loaded database for every test
@pytest.fixture
def cursor(server):
	container, config = server
	sql = b"DROP DATABASE IF EXISTS rlms;\n" + b"\n".join((DB_DIR / name).read_bytes() for name in SCRIPTS)
	docker("exec", "-i", "-e", "MYSQL_PWD", container, "mysql", "-uroot", data=sql)
	connection = mysql.connector.connect(database="rlms", **config)
	yield connection.cursor()
	connection.close()