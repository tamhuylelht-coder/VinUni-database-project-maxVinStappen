# Each MySQL account is refused what its role does not allow.
# Run: docker compose -f docker/docker-compose.yml exec web python tests/nhan/check_roles.py
# Refused statements change nothing, so this is safe on demo data.
from pathlib import Path
import sys

import mysql.connector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.db import connect, run

ALLOWED = [
	('auth', 'SELECT password_hash FROM app_user LIMIT 1'),
	('public', 'SELECT * FROM v_driver_standings LIMIT 1'),
	('public', 'SELECT * FROM v_final_penalties LIMIT 1'),
	('steward', 'SELECT * FROM penalty LIMIT 1'),
	('steward', 'SELECT * FROM v_race_entries LIMIT 1'),
	('steward', 'SELECT * FROM v_driver_active_points LIMIT 1'),
	('manager', 'SELECT * FROM expense LIMIT 1'),
	('admin', 'SELECT * FROM audit_log LIMIT 1'),
]
REFUSED = [
	('auth', 'SELECT * FROM contract'),
	('auth', "UPDATE app_user SET role = 'admin' WHERE 1 = 0"),
	('public', 'SELECT password_hash FROM app_user'),
	('public', 'SELECT * FROM penalty'),
	('public', 'SELECT * FROM expense'),
	('public', 'SELECT * FROM v_race_entries'),
	('public', "UPDATE race SET status = 'completed' WHERE 1 = 0"),
	('steward', 'SELECT * FROM contract'),
	('steward', 'SELECT * FROM expense'),
	('steward', 'SELECT * FROM app_user'),
	('steward', 'INSERT INTO penalty (race_id) VALUES (0)'),
	('steward', 'UPDATE race_result SET final_pos = 1 WHERE 1 = 0'),
	('steward', 'CALL sp_schedule_race(0, 0, 0, NULL, @r)'),
	('manager', 'SELECT * FROM app_user'),
	('manager', 'SELECT * FROM audit_log'),
	('manager', 'UPDATE expense SET amount = 0 WHERE 1 = 0'),
	('manager', 'CALL sp_finalize_race(0)'),
	('admin', "UPDATE audit_log SET action = 'x' WHERE 1 = 0"),
	('admin', 'DELETE FROM audit_log WHERE 1 = 0'),
	('admin', "UPDATE race SET status = 'finalized' WHERE 1 = 0"),
	('admin', 'CALL sp_record_penalty(0, 0, 0, NULL, 0, 0, 0, @p, @b)'),
]
# Access denied to a table, a column or a procedure
DENIED = {1142, 1143, 1370}

connections = {name: connect(name) for name in ('auth', 'public', 'steward', 'manager', 'admin')}
failed = 0
for expected, checks in (('allowed', ALLOWED), ('refused', REFUSED)):
	for account, statement in checks:
		try:
			run(connections[account], statement)
			outcome = 'allowed'
		except mysql.connector.Error as error:
			outcome = 'refused' if error.errno in DENIED else f'error {error.errno}'
		failed += outcome != expected
		print('PASS' if outcome == expected else 'FAIL', f'rlms_{account:8}', outcome, ' ', statement)
print(f'{len(ALLOWED) + len(REFUSED) - failed} passed, {failed} failed')
sys.exit(bool(failed))
