# Times each query with its index hidden and visible; writes plans.txt
import re
import statistics
import subprocess
from pathlib import Path

OUT = Path(__file__).with_name('plans.txt')
MYSQL = ['docker', 'exec', '-i', 'rlms-perf', 'mysql', '-h127.0.0.1', '-uroot', '-pdevpass', '-N', '-r', 'rlms']

LAPS = 'SELECT race_id, lap_no, lap_time_ms, pit_duration_ms FROM lap WHERE driver_id = 59'
PENALTY = ("SELECT SUM(penalty_points) FROM penalty WHERE driver_id = 59 "
	"AND issued_at > '2026-12-29' - INTERVAL 12 MONTH")
EXPENSE = ("SELECT SUM(amount) FROM expense WHERE team_id = 1 AND season_id = 25 "
	"AND category NOT IN ('marketing', 'driver_salary')")
RACE = 'SELECT * FROM {} WHERE race_id = 300'


def run(sql):
	return subprocess.run(MYSQL, input=sql, capture_output=True, text=True, check=True).stdout


# Median of five runs, after one warm-up
def measure(title, query):
	run(f'EXPLAIN ANALYZE {query};')
	plans = [run(f'EXPLAIN ANALYZE {query};').strip() for _ in range(5)]
	times = [float(re.search(r'actual time=[\d.]+\.\.([\d.e+-]+)', p)[1]) for p in plans]
	median = statistics.median_low(times)
	plan = plans[times.index(median)]

	# Rows read by the deepest step
	leaf = plan.splitlines()[-1]
	rows, loops = re.search(r'actual time=\S+ rows=([\d.e+]+) loops=(\d+)', leaf).groups()
	examined = round(float(rows) * int(loops))
	print(f'{title}: {median} ms, {examined} rows examined')
	return f'== {title}\n{query};\nmedian {median} ms, rows examined {examined}, runs {times}\n{plan}\n'


report = []
for table, index, query in [('lap', 'ix_lap_driver', LAPS), ('penalty', 'ix_penalty_driver', PENALTY),
		('expense', 'ix_expense_team', EXPENSE)]:
	# Hide, measure, always restore
	try:
		run(f'ALTER TABLE {table} ALTER INDEX {index} INVISIBLE;')
		report.append(measure(f'{index} hidden', query))
	finally:
		run(f'ALTER TABLE {table} ALTER INDEX {index} VISIBLE;')
	report.append(measure(f'{index} visible', query))

# One race, plain and partitioned
for table in ('lap', 'lap_part'):
	report.append(measure(f'one race on {table}', RACE.format(table)))
	report.append(run(f'EXPLAIN {RACE.format(table)};'))

OUT.write_text('\n'.join(report), encoding='utf-8', newline='\n')
