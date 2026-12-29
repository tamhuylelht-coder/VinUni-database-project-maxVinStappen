# Checks the audit log in rlms-db, then restores the demo data
import subprocess
import sys
from pathlib import Path

DB = Path(__file__).resolve().parents[2] / 'db'
MYSQL = 'mysql -h127.0.0.1 -uroot -pdevpass'
failures = []


# Helpers
def docker(args, data=None):
	return subprocess.run(['docker'] + args, input=data, capture_output=True)


def sql(text, ok=True):
	p = docker(['exec', '-i', 'rlms-db', 'sh', '-c', f'{MYSQL} -N -r rlms'], text.encode())
	if ok and p.returncode:
		raise SystemExit(p.stderr.decode())
	return p.stdout.decode().strip() if ok else p.stderr.decode()


def check(name, good, detail=''):
	print(('PASS ' if good else 'FAIL ') + name + (f'  [{detail}]' if detail else ''))
	if not good:
		failures.append(name)


def reset():
	docker(['cp', str(DB), 'rlms-db:/tmp/'])
	p = docker(['exec', '-w', '/tmp/db', 'rlms-db', 'sh', '-c', f'{MYSQL} < demo/demo_reset.sql'])
	if p.returncode:
		raise SystemExit(p.stderr.decode())


reset()
try:
	# Triggers present
	n = sql("SELECT COUNT(*) FROM information_schema.triggers WHERE trigger_schema='rlms' AND trigger_name LIKE 'trg_audit%'")
	check('17 audit triggers', n == '17', n)

	# Insert, update and delete are each logged
	sql("""SET @app_user_id = 1;
		INSERT INTO expense (expense_id, team_id, season_id, category, amount, expense_date)
		VALUES (9999, 1, 3, 'staff', 100, '2026-12-01');
		UPDATE expense SET amount = 200 WHERE expense_id = 9999;
		DELETE FROM expense WHERE expense_id = 9999;""")
	got = sql('SELECT action, app_user_id FROM audit_log ORDER BY log_id').split('\n')
	check('insert, update and delete logged with the user', got == ['INSERT\t1', 'UPDATE\t1', 'DELETE\t1'], str(got))

	# Changes outside the application have no user
	sql('UPDATE app_user SET username = username WHERE user_id = 5')
	row = sql("SELECT IFNULL(app_user_id,'NULL'), db_account, new_values FROM audit_log ORDER BY log_id DESC LIMIT 1")
	check('outside change has no app user', row.startswith('NULL\troot@'), row.split('\t')[1])
	check('password hash is not logged', 'password' not in row and '$2b$' not in row)

	# The log rejects changes
	for stmt in ('UPDATE audit_log SET action = action', 'DELETE FROM audit_log'):
		check(f'rejected: {stmt}', 'The audit log cannot be changed' in sql(stmt, ok=False))

	# A rejected change leaves no row
	before = sql('SELECT COUNT(*) FROM audit_log')
	sql('UPDATE race_result SET grid_pos = grid_pos WHERE race_id = 1', ok=False)
	check('rejected change is not logged', sql('SELECT COUNT(*) FROM audit_log') == before)

	# Example row for the report
	sql("SET @app_user_id = 2; CALL sp_record_penalty(29, 3, 2, 'Causing a collision', 5, 2, FALSE, @p, @b);")
	print(sql("""SELECT log_id, app_user_id, db_account, table_name, action, row_pk, new_values, changed_at
		FROM audit_log WHERE table_name='penalty' ORDER BY log_id DESC LIMIT 1"""))

	# Known limit: root can empty the log
	sql('TRUNCATE TABLE audit_log')
	check('limit confirmed: TRUNCATE by root empties the log', sql('SELECT COUNT(*) FROM audit_log') == '0')
finally:
	reset()

print(f'\n{len(failures)} failing')
sys.exit(bool(failures))
