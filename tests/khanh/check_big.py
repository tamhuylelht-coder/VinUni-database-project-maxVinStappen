# Checks the large dataset in rlms-perf; does not change it
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / 'db' / 'perf' / 'big_generate.py'
DATA = ROOT / 'db' / 'perf' / 'data' / 'big_data.sql'
failures = []


# Helpers
def rows(sql):
	p = subprocess.run(['docker', 'exec', 'rlms-perf', 'mysql', '-h127.0.0.1', '-uroot', '-pdevpass', '-N', 'rlms', '-e', sql],
		capture_output=True, text=True, check=True)
	return [line.split('\t') for line in p.stdout.splitlines()]


def one(sql):
	return int(rows(sql)[0][0])


def check(name, good, detail=''):
	print(('PASS ' if good else 'FAIL ') + name + (f'  [{detail}]' if detail != '' else ''))
	if not good:
		failures.append(name)


def digest():
	subprocess.run([sys.executable, str(GEN), '--no-load'], check=True, capture_output=True)
	return hashlib.sha256(DATA.read_bytes()).hexdigest()


# Repeatable file
check('two runs give identical data', digest() == digest())

# Size and race IDs
for table, want in [('season', 25), ('race', 600), ('team', 10), ('driver', 100), ('race_result', 12000)]:
	got = one(f'SELECT COUNT(*) FROM {table}')
	check(f'{table} has {want} rows', got == want, got)
ids = rows('SELECT MIN(race_id), MAX(race_id) FROM race')[0]
check('race IDs run from 1 to 600', ids == ['1', '600'], ids)
laps = one('SELECT COUNT(*) FROM lap')
check('about 720,000 laps', 690_000 <= laps <= 750_000, laps)
for table in ('penalty', 'expense'):
	got = one(f'SELECT COUNT(*) FROM {table}')
	check(f'{table} has data to query', got > 3000, got)

# Partitioned copy
check('lap_part holds every lap', one('SELECT COUNT(*) FROM lap_part') == laps)
parts = rows("""SELECT partition_name, table_rows FROM information_schema.partitions
	WHERE table_schema='rlms' AND table_name='lap_part' ORDER BY 1""")
check('all five partitions have rows', len(parts) == 5 and all(int(n) > 0 for _, n in parts), parts)

# Consistency
bad = one("""SELECT COUNT(*) FROM race_result rr
	LEFT JOIN (SELECT race_id, driver_id, COUNT(*) n FROM lap GROUP BY 1,2) l USING (race_id, driver_id)
	WHERE COALESCE(l.n,0) <> rr.laps_completed""")
check('laps agree with laps_completed', bad == 0, bad)

print(f'\n{len(failures)} failing')
sys.exit(bool(failures))
