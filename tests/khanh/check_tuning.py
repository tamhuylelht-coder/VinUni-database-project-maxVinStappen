# Checks indexes are visible and used; does not change data
import subprocess
import sys

failures = []


# Helpers
def run(sql):
	p = subprocess.run(['docker', 'exec', 'rlms-perf', 'mysql', '-h127.0.0.1', '-uroot', '-pdevpass', '-N', 'rlms', '-e', sql],
		capture_output=True, text=True, check=True)
	return p.stdout.strip()


def check(name, good, detail):
	print(('PASS ' if good else 'FAIL ') + name + f'  [{detail}]')
	if not good:
		failures.append(name)


hidden = run("SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema='rlms' AND is_visible='NO'")
check('no index left hidden', hidden == '0', hidden)

# Each query uses its index
for index, query in [
		('ix_lap_driver', 'SELECT race_id, lap_time_ms FROM lap WHERE driver_id = 59'),
		('ix_penalty_driver', "SELECT SUM(penalty_points) FROM penalty WHERE driver_id = 59 AND issued_at > '2025-12-29'"),
		('ix_expense_team', 'SELECT SUM(amount) FROM expense WHERE team_id = 1 AND season_id = 25')]:
	plan = run(f'EXPLAIN FORMAT=TREE {query}')
	check(f'{index} is used', index in plan, plan.split('->')[-1].strip()[:70])

# Only one partition is read
part = run('EXPLAIN SELECT * FROM lap_part WHERE race_id = 300').split('\t')[3]
check('race 300 reads one partition', part == 'p3', part)

print(f'\n{len(failures)} failing')
sys.exit(bool(failures))
