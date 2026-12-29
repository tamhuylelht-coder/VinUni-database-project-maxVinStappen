# Runs the demo then the reset; rebuilds the rlms database in rlms-db first
import subprocess
import sys
from pathlib import Path

DB = Path(__file__).resolve().parents[2] / 'db'
MYSQL = 'mysql -h127.0.0.1 -uroot -pdevpass'
TABLES = ('season, track, team, driver, points_scheme, app_user, contract, race, expense, '
	'race_result, lap, penalty, driver_ban, audit_log')
failures = []


# Helpers
def docker(args, data=None):
	p = subprocess.run(['docker'] + args, input=data, capture_output=True)
	return p.returncode, p.stdout.decode(), p.stderr.decode()


def sql(text, extra=''):
	code, out, err = docker(['exec', '-i', 'rlms-db', 'sh', '-c', f'{MYSQL} {extra}'], text.encode())
	if code and '--force' not in extra:
		raise SystemExit(err)
	return out + err


def check(name, good, detail=''):
	print(('PASS ' if good else 'FAIL ') + name + (f'  [{detail}]' if detail else ''))
	if not good:
		failures.append(name)


def state():
	return sql(f'CHECKSUM TABLE {TABLES};', '-N rlms')


def objects():
	return sql("SELECT (SELECT COUNT(*) FROM information_schema.triggers WHERE trigger_schema='rlms'), "
		"(SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema='rlms');", '-N').split('mysql:')[0].split()


def reset():
	docker(['cp', str(DB), 'rlms-db:/tmp/'])
	code, _, err = docker(['exec', '-w', '/tmp/db', 'rlms-db', 'sh', '-c', f'{MYSQL} < demo/demo_reset.sql'])
	check('reset runs without errors', code == 0, '' if code == 0 else err.strip()[-200:])


# Fresh database
sql('DROP DATABASE IF EXISTS rlms;')
for name in ('01_schema', '02_indexes', '03_views', '04_routines', '05_triggers', '06_seed', '07_audit'):
	sql((DB / f'{name}.sql').read_text(encoding='utf-8'))
start, made = state(), objects()

# Demo steps, continuing past the two intended rejections
out = sql((DB / 'demo' / 'demo_steps.sql').read_text(encoding='utf-8'), '-t --force')
check('banned driver is rejected', 'This driver is banned from this race' in out)
check('audit log cannot be deleted', 'The audit log cannot be changed' in out)
check('only those two errors', out.count('ERROR ') == 2, str(out.count('ERROR ')))
check('demo changes the data', state() != start)

# Reset twice
for _ in range(2):
	reset()
	check('same state as the start', state() == start)
check('triggers and procedures untouched', objects() == made, str(made))

print(f'\n{len(failures)} failing')
sys.exit(bool(failures))
