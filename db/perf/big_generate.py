# Builds the large dataset and loads it into the rlms-perf container
import random
import subprocess
import sys
import time
from datetime import date, timedelta
from pathlib import Path

random.seed(3030)
DB = Path(__file__).resolve().parents[1]
OUT = DB / 'perf' / 'data' / 'big_data.sql'
BATCH = 5000
YEARS = range(2002, 2027)
MYSQL = ['docker', 'exec', '-i', 'rlms-perf', 'mysql', '-h127.0.0.1', '-uroot', '-pdevpass']


# One multi-row INSERT per batch, each its own transaction
def insert(f, table, cols, rows):
	for i in range(0, len(rows), BATCH):
		body = ',\n'.join('(%s)' % ','.join('NULL' if v is None else repr(v) for v in r) for r in rows[i:i + BATCH])
		f.write(f'INSERT INTO {table} ({cols}) VALUES\n{body};\n')


def generate():
	OUT.parent.mkdir(exist_ok=True)
	with OUT.open('w', encoding='utf-8', newline='\n') as f:
		f.write('USE rlms;\n')

		# Reference data
		insert(f, 'season', 'season_id, year, start_date, end_date, cost_cap_amount',
			[(i, y, f'{y}-01-01', f'{y}-12-31', 135000000) for i, y in enumerate(YEARS, 1)])
		tracks = [(i, f'Circuit {i:02}', 'Vietnam', round(random.uniform(4.0, 6.5), 3), random.randint(55, 68))
			for i in range(1, 25)]
		insert(f, 'track', 'track_id, name, country, length_km, laps', tracks)
		insert(f, 'team', 'team_id, name, base_country', [(i, f'Team {i:02}', 'Vietnam') for i in range(1, 11)])
		insert(f, 'driver', 'driver_id, name, nationality, date_of_birth, license_no',
			[(i, f'Driver {i:03}', 'Vietnam', '1990-01-01', f'RL-{i:04}') for i in range(1, 101)])
		insert(f, 'app_user', 'user_id, username, password_hash, role', [(1, 'steward', 'x', 'steward')])

		# Races, results, laps and penalties
		races, results, laps, penalties = [], [], [], []
		for season, year in enumerate(YEARS, 1):
			grid = random.sample(range(1, 101), 20)
			for rnd, track in enumerate(random.sample(range(1, 25), 24), 1):
				race = len(races) + 1
				day = date(year, 2, 1) + timedelta(weeks=2 * (rnd - 1))
				races.append((race, season, track, rnd, str(day), 'finalized'))
				_, _, _, km, total = tracks[track - 1]
				base = int(km / 210 * 3_600_000)
				finishers = []
				for seat, driver in enumerate(grid):
					done = total if random.random() > 0.05 else random.randint(1, total - 1)
					stops = random.sample(range(10, total - 5), 2)
					times = []
					for n in range(1, done + 1):
						pit = random.randint(2100, 3600) if n in stops else None
						t = base + random.randint(-900, 900) + (19000 + pit if pit else 0)
						times.append(t)
						laps.append((race, driver, n, t, pit))
					finished = done == total
					results.append([race, driver, seat // 2 + 1, seat + 1, done,
						sum(times) if finished else None, 'finished' if finished else 'dnf', None])
					if finished:
						finishers.append(results[-1])
				for pos, row in enumerate(sorted(finishers, key=lambda r: r[5]), 1):
					row[7] = pos
				for driver in random.choices(grid, k=10):
					penalties.append((race, driver, 1, random.choice((0, 5, 10)), random.randint(0, 3), f'{day} 18:00:00'))
		insert(f, 'race', 'race_id, season_id, track_id, round_no, race_date, status', races)
		insert(f, 'race_result', 'race_id, driver_id, team_id, grid_pos, laps_completed, total_time_ms, status, final_pos',
			results)
		insert(f, 'lap', 'race_id, driver_id, lap_no, lap_time_ms, pit_duration_ms', laps)
		insert(f, 'penalty', 'race_id, driver_id, issued_by, time_penalty_s, penalty_points, issued_at', penalties)

		# Expenses, four a month per category
		cats = ('staff', 'aerodynamics', 'power_unit', 'logistics', 'marketing', 'driver_salary')
		expenses = [(team, season, cat, random.randint(100_000, 900_000), f'{year}-{month:02}-{day:02}')
			for season, year in enumerate(YEARS, 1) for team in range(1, 11) for cat in cats
			for month in range(1, 13) for day in (3, 10, 17, 24)]
		insert(f, 'expense', 'team_id, season_id, category, amount, expense_date', expenses)


# Run SQL and return seconds taken
def run(source):
	start = time.perf_counter()
	if isinstance(source, Path):
		with source.open('rb') as f:
			subprocess.run(MYSQL, stdin=f, check=True)
	else:
		subprocess.run(MYSQL, input=source.encode(), check=True)
	return time.perf_counter() - start


generate()
print(f'Wrote {OUT.name}: {OUT.stat().st_size / 1e6:.0f} MB')
if '--no-load' not in sys.argv:
	# Fresh schema and indexes, then data, then the partitioned copy
	run('DROP DATABASE IF EXISTS rlms;')
	run(DB / '01_schema.sql')
	run(DB / '02_indexes.sql')
	data = run(OUT)
	copy = run('INSERT INTO rlms.lap_part SELECT * FROM rlms.lap;')
	run('ANALYZE TABLE rlms.lap, rlms.lap_part, rlms.penalty, rlms.expense;')
	print(f'Data load {data:.1f} s, lap_part copy {copy:.1f} s')
	run("SELECT 'lap' t, COUNT(*) n FROM rlms.lap UNION ALL SELECT 'penalty', COUNT(*) FROM rlms.penalty "
		"UNION ALL SELECT 'expense', COUNT(*) FROM rlms.expense;")
