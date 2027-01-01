# Overview, records and audit log
import json
import re

from flask import Blueprint, abort, flash, redirect, request, url_for
from mysql.connector import Error as MySQLError

from ..auth import MAX_PASSWORD, MIN_PASSWORD, hash_password, require_role, valid_length
from ..db import first, sql
from .common import RACE, explain, get_seasons, show

bp = Blueprint('admin', __name__, url_prefix='/admin')

# Fixed list of tables and columns. Names in SQL come only from here.
ENTITIES = {
	'seasons': ('season', 'season_id', ['year', 'start_date', 'end_date', 'cost_cap_amount']),
	'tracks': ('track', 'track_id', ['name', 'country', 'length_km', 'laps']),
	'races': ('race', 'race_id', ['season_id', 'track_id', 'round_no', 'race_date']),
	'teams': ('team', 'team_id', ['name', 'base_country', 'founded_year']),
	'drivers': ('driver', 'driver_id', ['name', 'nationality', 'date_of_birth', 'license_no']),
	'contracts': ('contract', 'contract_id', ['driver_id', 'team_id', 'role', 'salary', 'start_date', 'end_date']),
	'expenses': ('expense', 'expense_id', ['team_id', 'season_id', 'category', 'amount', 'expense_date', 'description']),
	'users': ('app_user', 'user_id', ['username', 'role', 'team_id']),
}
CHOICES = {
	('contract', 'role'): ['race', 'reserve'],
	('app_user', 'role'): ['public', 'steward', 'manager', 'admin'],
	('expense', 'category'): ['staff', 'aerodynamics', 'power_unit', 'logistics', 'marketing', 'driver_salary'],
}
OPTIONAL = {('contract', 'salary'), ('contract', 'end_date'), ('expense', 'description'),
	('team', 'founded_year'), ('app_user', 'team_id')}
NUMBERS = {'year', 'founded_year', 'length_km', 'laps', 'round_no', 'amount', 'salary', 'cost_cap_amount'}
LABELS = {'license_no': 'License number', 'round_no': 'Round', 'length_km': 'Length (km)',
	'cost_cap_amount': 'Cost cap', 'base_country': 'Country', 'founded_year': 'Founded',
	'is_dsq': 'Disqualified', 'time_penalty_s': 'Time penalty (s)', 'total_time_ms': 'Race time (ms)'}

# Conditions and joins used by several queries
TODAY = "CURDATE() BETWEEN c.start_date AND COALESCE(c.end_date, '9999-12-31')"
STATE = f"IF({TODAY}, 'current', IF(c.start_date > CURDATE(), 'upcoming', 'ended')) AS state"
CONTRACTS = f"""
	SELECT c.contract_id AS id, c.*, d.name AS driver_name, t.name AS team_name, {STATE}
	FROM contract c JOIN driver d USING (driver_id) JOIN team t USING (team_id)"""
RACES = """
	SELECT r.race_id AS id, r.*, t.name AS track_name, s.year
	FROM race r JOIN track t USING (track_id) JOIN season s USING (season_id)"""

# Columns and query of each list
LISTS = {
	'drivers': ([('name', 'Driver'), ('team_name', 'Team today'), ('role', 'Role'), ('nationality', 'Nationality'),
		('license_no', 'License'), ('active_points', 'Penalty points')], f"""
		SELECT d.driver_id AS id, d.*, c.role, t.team_id, t.name AS team_name, a.active_points
		FROM driver d
		JOIN v_driver_active_points a USING (driver_id)
		LEFT JOIN contract c ON c.driver_id = d.driver_id AND {TODAY}
		LEFT JOIN team t ON t.team_id = c.team_id
		ORDER BY d.name, d.driver_id"""),
	'teams': ([('name', 'Team'), ('drivers', 'Drivers today'), ('base_country', 'Country'),
		('founded_year', 'Founded'), ('managers', 'Managers')], f"""
		SELECT t.team_id AS id, t.*,
		       (SELECT GROUP_CONCAT(d.name ORDER BY c.role, d.name SEPARATOR ', ')
		        FROM contract c JOIN driver d USING (driver_id)
		        WHERE c.team_id = t.team_id AND {TODAY}) AS drivers,
		       (SELECT GROUP_CONCAT(u.username ORDER BY u.username SEPARATOR ', ')
		        FROM app_user u WHERE u.team_id = t.team_id) AS managers
		FROM team t ORDER BY t.name"""),
	'contracts': ([('driver_name', 'Driver'), ('team_name', 'Team'), ('role', 'Role'), ('state', 'State'),
		('start_date', 'From'), ('end_date', 'Until'), ('salary', 'Salary')],
		CONTRACTS + " ORDER BY FIELD(state, 'current', 'upcoming', 'ended'), t.name, c.role, d.name"),
	'expenses': ([('expense_date', 'Date'), ('team_name', 'Team'), ('year', 'Season'), ('category', 'Category'),
		('description', 'Description'), ('amount', 'Amount')], """
		SELECT e.expense_id AS id, e.*, t.name AS team_name, s.year
		FROM expense e JOIN team t USING (team_id) JOIN season s USING (season_id)
		ORDER BY e.expense_date DESC, t.name"""),
	'races': ([('year', 'Season'), ('round_no', 'Round'), ('track_name', 'Circuit'), ('race_date', 'Date'),
		('status', 'Status')], RACES + ' ORDER BY r.race_date DESC'),
	'seasons': ([('year', 'Season'), ('start_date', 'From'), ('end_date', 'Until'), ('progress', 'Finalized rounds'),
		('cost_cap_amount', 'Cost cap')], """
		SELECT s.season_id AS id, s.*, CONCAT(COUNT(IF(r.status = 'finalized', 1, NULL)), ' of ', COUNT(r.race_id)) AS progress
		FROM season s LEFT JOIN race r USING (season_id)
		GROUP BY s.season_id ORDER BY s.year DESC"""),
	'tracks': ([('name', 'Circuit'), ('country', 'Country'), ('length_km', 'Length (km)'), ('laps', 'Laps'),
		('races', 'Races held')], """
		SELECT t.track_id AS id, t.*, (SELECT COUNT(*) FROM race r WHERE r.track_id = t.track_id) AS races
		FROM track t ORDER BY t.name"""),
	'users': ([('username', 'Username'), ('role', 'Role'), ('team_name', 'Team')], """
		SELECT u.user_id AS id, u.username, u.role, u.team_id, t.name AS team_name
		FROM app_user u LEFT JOIN team t USING (team_id) ORDER BY u.username"""),
}
# Name columns and the record each one opens
LINKS = {'driver_name': ('drivers', 'driver_id'), 'team_name': ('teams', 'team_id'), 'year': ('seasons', 'season_id'),
	'track_name': ('tracks', 'track_id')}
MAIN = {'drivers': 'name', 'teams': 'name', 'races': 'track_name', 'seasons': 'year', 'tracks': 'name',
	'users': 'username'}

# Tables that block a delete: (table, column, name)
USED_BY = {
	'season': [('race', 'season_id', 'races'), ('expense', 'season_id', 'expenses')],
	'track': [('race', 'track_id', 'races')],
	'team': [('contract', 'team_id', 'contracts'), ('race_result', 'team_id', 'race results'),
		('expense', 'team_id', 'expenses'), ('app_user', 'team_id', 'user accounts')],
	'driver': [('contract', 'driver_id', 'contracts'), ('race_result', 'driver_id', 'race results'),
		('penalty', 'driver_id', 'penalties')],
	'race': [('race_result', 'race_id', 'race results'), ('penalty', 'race_id', 'penalties'),
		('driver_ban', 'banned_race_id', 'race bans')],
	'app_user': [('penalty', 'issued_by', 'penalties'), ('audit_log', 'app_user_id', 'audit log entries')],
}


def label(field):
	return LABELS.get(field) or field.removesuffix('_id').replace('_', ' ').capitalize()


def get_entity(entity):
	return ENTITIES.get(entity) or abort(404)


def get_row(entity, row_id):
	table, key, fields = get_entity(entity)
	return first(f"SELECT {key} AS id, {', '.join(fields)} FROM {table} WHERE {key} = %s", row_id) or abort(404)


# Add the address of the record behind each name
def linked(rows, entity=None):
	for row in rows:
		row['links'] = {name: f'/admin/{target}/{row[key]}' for name, (target, key) in LINKS.items()
			if row.get(name) and row.get(key)}
		if entity in MAIN:
			row['links'][MAIN[entity]] = f"/admin/{entity}/{row['id']}"
	return rows


def usage(table, row_id):
	counts = [(first(f'SELECT COUNT(*) AS n FROM {name} WHERE {column} = %s', row_id)['n'], text)
		for name, column, text in USED_BY.get(table, [])]
	return ', '.join(f'{text} ({n:,})' for n, text in counts if n)


# Return address of a form; only pages of this blueprint are accepted
def return_path(default):
	back = request.values.get('back', '')
	return back if re.fullmatch(r'/admin(/[a-z]+(/\d+)?)?', back) else default


# Start page: gaps that need a decision, and the latest changes
@bp.get('')
@require_role('admin')
def overview():
	tasks = []
	if not first('SELECT 1 FROM season WHERE CURDATE() BETWEEN start_date AND end_date'):
		tasks.append(('No season covers today', 'Races and expenses need a season.', 'Add season', '/admin/seasons/new'))
	for row in sql(f"""
			SELECT t.team_id, t.name, COUNT(c.contract_id) AS n FROM team t
			LEFT JOIN contract c ON c.team_id = t.team_id AND c.role = 'race' AND {TODAY}
			GROUP BY t.team_id HAVING n < 2 ORDER BY n, t.name"""):
		tasks.append((row['name'], f"{row['n']} of 2 race drivers under contract", 'Add contract',
			f"/admin/contracts/new?team_id={row['team_id']}&role=race&back=/admin"))
	for row in sql(f"""
			SELECT d.driver_id, d.name FROM driver d
			WHERE NOT EXISTS (SELECT 1 FROM contract c WHERE c.driver_id = d.driver_id AND {TODAY}) ORDER BY d.name"""):
		tasks.append((row['name'], 'No contract today', 'Add contract',
			f"/admin/contracts/new?driver_id={row['driver_id']}&back=/admin"))
	for row in sql(CONTRACTS + f"""
			WHERE {TODAY} AND c.end_date <= CURDATE() + INTERVAL 90 DAY
				AND NOT EXISTS (SELECT 1 FROM contract x WHERE x.driver_id = c.driver_id AND x.start_date > c.end_date)
			ORDER BY c.end_date"""):
		tasks.append((row['driver_name'], f"Contract with {row['team_name']} ends on {row['end_date']}", 'Open driver',
			f"/admin/drivers/{row['driver_id']}"))
	seasons = get_seasons()
	for row in sql("SELECT * FROM v_cost_cap_status WHERE season_id = %s AND breach <> 'within_cap' ORDER BY points_deduction DESC",
			seasons[0]['season_id'] if seasons else 0):
		tasks.append((row['team_name'], f"{row['breach'].capitalize()} cost-cap breach in {seasons[0]['year']}, "
			f"{row['points_deduction']} points deducted", 'Open team', f"/admin/teams/{row['team_id']}"))
	return show('admin_home', tasks=tasks, changes=readable(sql(AUDIT + ' ORDER BY log_id DESC LIMIT 8')))


# Search by name over all main records
@bp.get('/search')
@require_role('admin')
def search():
	text = request.args.get('q', '').strip()
	rows = sql("""
		SELECT 'drivers' AS entity, driver_id AS id, name, license_no AS detail FROM driver
			WHERE INSTR(name, %s) OR INSTR(license_no, %s)
		UNION ALL SELECT 'teams', team_id, name, base_country FROM team WHERE INSTR(name, %s)
		UNION ALL SELECT 'tracks', track_id, name, country FROM track WHERE INSTR(name, %s)
		UNION ALL SELECT 'seasons', season_id, CAST(year AS CHAR), 'Season' FROM season WHERE year = %s
		UNION ALL SELECT 'users', user_id, username, role FROM app_user WHERE INSTR(username, %s)
		""", *[text] * 6) if text else []
	# A single match opens directly
	if len(rows) == 1:
		return redirect(f"/admin/{rows[0]['entity']}/{rows[0]['id']}")
	for row in rows:
		row['links'] = {'name': f"/admin/{row['entity']}/{row['id']}"}
		row['type'] = row['entity'][:-1].capitalize()
	return show('admin_search', text=text, rows=rows)


# Audit log
AUDIT = 'SELECT a.*, u.username FROM audit_log a LEFT JOIN app_user u ON u.user_id = a.app_user_id'


@bp.route('/audit', methods=['GET', 'POST'])
@require_role('admin')
def audit():
	if request.method == 'POST':
		return redirect(url_for('admin.audit', table_name=request.form['table_name'], action=request.form['action']))
	table, action = request.args.get('table_name', ''), request.args.get('action', '')
	return show('admin_audit', rows=readable(sql(AUDIT + """
		WHERE (%s = '' OR table_name = %s) AND (%s = '' OR action = %s)
		ORDER BY log_id DESC LIMIT 500""", table, table, action, action)))


# Turn keys and JSON of the log into names and changed fields
def readable(rows):
	if not rows:
		return rows
	names = {
		'driver_id': {row['id']: row['name'] for row in sql('SELECT driver_id AS id, name FROM driver')},
		'team_id': {row['id']: row['name'] for row in sql('SELECT team_id AS id, name FROM team')},
		'season_id': {row['id']: row['year'] for row in sql('SELECT season_id AS id, year FROM season')},
		'race_id': {row['id']: f"{row['year']} round {row['round_no']}, {row['track_name']}" for row in sql(RACES)},
		'issued_by': {row['id']: row['username'] for row in sql('SELECT user_id AS id, username FROM app_user')},
	}

	def value(field, data):
		found = data.get(field)
		return names.get(field, {}).get(found, found)

	for row in rows:
		old, new = (json.loads(data) if isinstance(data, (str, bytes, bytearray)) else data or {}
			for data in (row['old_values'], row['new_values']))
		data = new or old
		row['who'] = row['username'] or row['db_account']
		row['record'] = ' · '.join(str(value(field, data)) for field in ('username', 'driver_id', 'race_id', 'team_id')
			if data.get(field) is not None) or row['row_pk']
		row['changes'] = [(label(field), value(field, old), value(field, new)) for field in data
			if old.get(field) != new.get(field)]
	return rows


# Record list
@bp.get('/<entity>')
@require_role('admin')
def records(entity):
	get_entity(entity)
	columns, query = LISTS[entity]
	return show('admin_list', entity=entity, title=entity.title(), columns=columns, rows=linked(sql(query), entity))


# Record page. A section is (title, columns, rows, text and address of its button).
@bp.get('/<entity>/<int:row_id>')
@require_role('admin')
def record(entity, row_id):
	table, _, _ = get_entity(entity)
	row = get_row(entity, row_id)
	if entity not in PAGES:
		return redirect(url_for('admin.edit', entity=entity, row_id=row_id))
	title, facts, sections = PAGES[entity](row_id, row)
	return show('admin_record', entity=entity, row=row, title=title, facts=facts, sections=sections,
		used=usage(table, row_id))


def driver_page(row_id, row):
	back = f'&back=/admin/drivers/{row_id}'
	contracts = linked(sql(CONTRACTS + ' WHERE c.driver_id = %s ORDER BY c.start_date DESC', row_id))
	now = next((c for c in contracts if c['state'] == 'current'), None)
	points = first('SELECT active_points FROM v_driver_active_points WHERE driver_id = %s', row_id)['active_points']
	ban = first(RACE + """
		JOIN driver_ban b ON b.banned_race_id = r.race_id JOIN penalty p USING (penalty_id)
		WHERE p.driver_id = %s AND b.status = 'scheduled'""", row_id)
	facts = [
		('Team today', now['team_name'] if now else 'No contract', now and now['links']['team_name']),
		('Role', f"{now['role'].capitalize()} driver" if now else '—', None),
		('Contract until', (now['end_date'] or 'Open-ended') if now else '—', None),
		('Penalty points', f'{points} of 12', None),
		('Next ban', f"Round {ban['round_no']}, {ban['track_name']}" if ban else 'None', None),
		('Nationality', row['nationality'], None),
		('Date of birth', row['date_of_birth'], None),
		('License number', row['license_no'], None),
	]
	return row['name'], facts, [
		('Contracts', [('team_name', 'Team'), ('role', 'Role'), ('state', 'State'), ('start_date', 'From'),
			('end_date', 'Until'), ('salary', 'Salary')], contracts, 'contracts',
			('Add contract', f'/admin/contracts/new?driver_id={row_id}{back}')),
		('Race results', [('year', 'Season'), ('round_no', 'Round'), ('track_name', 'Circuit'), ('team_name', 'Team'),
			('status', 'Status'), ('final_pos', 'Position'), ('points', 'Points')], race_links(sql("""
			SELECT r.race_id, r.round_no, s.year, t.name AS track_name, rr.team_id, m.name AS team_name, rr.status,
			       rr.final_pos, IF(r.status = 'finalized', COALESCE(ps.points, 0), NULL) AS points
			FROM race_result rr JOIN race r USING (race_id) JOIN season s USING (season_id)
			JOIN track t USING (track_id) JOIN team m ON m.team_id = rr.team_id
			LEFT JOIN points_scheme ps ON ps.position = rr.final_pos
			WHERE rr.driver_id = %s ORDER BY r.race_date DESC""", row_id)), None, None),
		('Penalties', [('year', 'Season'), ('track_name', 'Circuit'), ('description', 'Reason'),
			('time_penalty_s', 'Seconds'), ('penalty_points', 'Penalty points'), ('is_dsq', 'DSQ')], race_links(sql("""
			SELECT p.*, s.year, t.name AS track_name
			FROM penalty p JOIN race r USING (race_id) JOIN season s USING (season_id) JOIN track t USING (track_id)
			WHERE p.driver_id = %s ORDER BY p.issued_at DESC""", row_id)), None, None),
	]


def team_page(row_id, row):
	back = f'&back=/admin/teams/{row_id}'
	seasons = get_seasons()
	season = seasons[0] if seasons else {'season_id': 0, 'year': '—'}
	cap = first('SELECT * FROM v_cost_cap_status WHERE team_id = %s AND season_id = %s', row_id, season['season_id'])
	contracts = linked(sql(CONTRACTS + """
		WHERE c.team_id = %s ORDER BY FIELD(state, 'current', 'upcoming', 'ended'), c.role, d.name""", row_id))
	now = [c for c in contracts if c['state'] == 'current']
	facts = [
		('Race drivers today', f"{sum(c['role'] == 'race' for c in now)} of 2", None),
		('Reserve drivers', sum(c['role'] == 'reserve' for c in now), None),
		('Country', row['base_country'], None),
		('Founded', row['founded_year'] or '—', None),
	]
	if cap:
		facts += [
			(f"Eligible spending {season['year']}", f"{cap['spent']:,.2f}", None),
			('Cost cap', f"{cap['cost_cap_amount']:,.2f}", None),
			('Cap status', cap['breach'].replace('_', ' ').capitalize(), None),
			('Points deducted', cap['points_deduction'], None),
		]
	return row['name'], facts, [
		('Drivers', [('driver_name', 'Driver'), ('role', 'Role'), ('state', 'State'), ('start_date', 'From'),
			('end_date', 'Until'), ('salary', 'Salary')], contracts, 'contracts',
			('Add contract', f'/admin/contracts/new?team_id={row_id}{back}')),
		('Expenses', [('expense_date', 'Date'), ('year', 'Season'), ('category', 'Category'),
			('description', 'Description'), ('amount', 'Amount')], linked(sql("""
			SELECT e.expense_id AS id, e.*, s.year FROM expense e JOIN season s USING (season_id)
			WHERE e.team_id = %s ORDER BY e.expense_date DESC""", row_id)), 'expenses',
			('Add expense', f"/admin/expenses/new?team_id={row_id}&season_id={season['season_id']}{back}")),
		('Managers', [('username', 'Username')], linked(sql(
			'SELECT user_id AS id, username FROM app_user WHERE team_id = %s ORDER BY username', row_id), 'users'), 'users',
			('Add manager', f'/admin/users/new?team_id={row_id}&role=manager{back}')),
	]


def season_page(row_id, row):
	back = f'&back=/admin/seasons/{row_id}'
	races = linked(sql(RACES + ' WHERE r.season_id = %s ORDER BY r.round_no', row_id), 'races')
	facts = [
		('Starts', row['start_date'], None),
		('Ends', row['end_date'], None),
		('Cost cap', f"{row['cost_cap_amount']:,.2f}", None),
		('Finalized rounds', f"{sum(r['status'] == 'finalized' for r in races)} of {len(races)}", None),
	]
	next_round = max((r['round_no'] for r in races), default=0) + 1
	return f"Season {row['year']}", facts, [
		('Calendar', [('round_no', 'Round'), ('track_name', 'Circuit'), ('race_date', 'Date'), ('status', 'Status')],
			races, 'races', ('Schedule race', f'/admin/races/new?season_id={row_id}&round_no={next_round}{back}')),
		('Cost cap', [('team_name', 'Team'), ('spent', 'Eligible spending'), ('breach', 'Status'),
			('points_deduction', 'Deduction')], linked(sql(
			'SELECT * FROM v_cost_cap_status WHERE season_id = %s ORDER BY spent DESC', row_id)), None, None),
	]


def track_page(row_id, row):
	facts = [('Country', row['country'], None), ('Length', f"{row['length_km']} km", None), ('Laps', row['laps'], None),
		('Race distance', f"{row['length_km'] * row['laps']:.1f} km", None)]
	races = sql(RACES + ' WHERE r.track_id = %s ORDER BY r.race_date DESC', row_id)
	return row['name'], facts, [
		('Races', [('year', 'Season'), ('round_no', 'Round'), ('race_date', 'Date'), ('status', 'Status')],
			race_links(races, 'race_date'), 'races',
			('Schedule race', f'/admin/races/new?track_id={row_id}&back=/admin/tracks/{row_id}')),
	]


def race_page(row_id, row):
	race = first(RACES + ' WHERE r.race_id = %s', row_id)
	facts = [
		('Season', race['year'], f"/admin/seasons/{race['season_id']}"),
		('Round', race['round_no'], None),
		('Circuit', race['track_name'], f"/admin/tracks/{race['track_id']}"),
		('Date', race['race_date'], None),
		('Status', race['status'].capitalize(), None),
		('Classification', 'Open race page', f'/races/{row_id}'),
	]
	row['locked'] = race['status'] == 'finalized'
	return f"{race['track_name']} {race['year']}", facts, [
		('Race bans', [('driver_name', 'Driver'), ('ban_status', 'Ban')], linked(sql("""
			SELECT d.driver_id, d.name AS driver_name, CONCAT(UPPER(LEFT(b.status, 1)), SUBSTRING(b.status, 2)) AS ban_status
			FROM driver_ban b JOIN penalty p USING (penalty_id) JOIN driver d USING (driver_id)
			WHERE b.banned_race_id = %s ORDER BY d.name""", row_id)), None, None),
	]


# Rows of one race open that race
def race_links(rows, column='track_name'):
	for row in linked(rows):
		row['links'][column] = f"/admin/races/{row['race_id']}"
	return rows


PAGES = {'drivers': driver_page, 'teams': team_page, 'seasons': season_page, 'tracks': track_page, 'races': race_page}


# Add and edit
@bp.route('/<entity>/new', methods=['GET', 'POST'])
@bp.route('/<entity>/<int:row_id>/edit', methods=['GET', 'POST'])
@require_role('admin')
def edit(entity, row_id=None):
	table, key, fields = get_entity(entity)
	row = get_row(entity, row_id) if row_id else {}
	# A new record can start with values from the page that opened the form
	values, status = row or request.args, 200
	if request.method == 'POST':
		try:
			saved_id = save(table, key, form_data(table, fields, row_id), row_id)
		except (ValueError, MySQLError) as error:
			if not explain(error):
				raise
			# Keep what was typed
			flash(explain(error), 'error')
			values, status = request.form, 422
		else:
			flash('Record saved', 'success')
			default = f'/admin/{entity}/{saved_id}' if entity in PAGES else f'/admin/{entity}'
			return redirect(return_path(default))
	cancel = return_path(f'/admin/{entity}/{row_id}' if row_id and entity in PAGES else f'/admin/{entity}')
	return show('admin_form', entity=entity, title=('Edit ' if row_id else 'Add ') + entity[:-1], row=row,
		name=record_name(entity, row_id), back=cancel, used=usage(table, row_id) if row_id else '',
		fields=form_fields(table, fields, values, bool(row_id))), status


# Name of a record in headings and confirmations
def record_name(entity, row_id):
	if not row_id:
		return ''
	if entity == 'contracts':
		row = first(CONTRACTS + ' WHERE c.contract_id = %s', row_id)
		return f"{row['driver_name']} · {row['team_name']}"
	if entity == 'expenses':
		row = first('SELECT t.name, e.expense_date, e.amount FROM expense e JOIN team t USING (team_id) WHERE expense_id = %s', row_id)
		return f"{row['name']} · {row['expense_date']} · {row['amount']:,.2f}"
	if entity == 'races':
		row = first(RACES + ' WHERE r.race_id = %s', row_id)
		return f"{row['track_name']} {row['year']}"
	return str(get_row(entity, row_id)[MAIN[entity]])


def form_data(table, fields, row_id):
	data = {field: request.form.get(field) or None for field in fields}
	if table == 'app_user' and (not row_id or request.form.get('password')):
		password = request.form.get('password', '')
		if not valid_length(password):
			raise ValueError(f'Use a password of {MIN_PASSWORD} to {MAX_PASSWORD} bytes.')
		data['password_hash'] = hash_password(password)
	return data


def save(table, key, data, row_id):
	if row_id:
		changes = ', '.join(field + ' = %s' for field in data)
		sql(f'UPDATE {table} SET {changes} WHERE {key} = %s', *data.values(), row_id)
		return row_id
	if table == 'race':
		# The procedure checks the calendar and gives a readable message
		sql('CALL sp_schedule_race(%s, %s, %s, %s, @r)', *data.values())
		return first('SELECT @r AS id')['id']
	marks = ', '.join(['%s'] * len(data))
	sql(f"INSERT INTO {table} ({', '.join(data)}) VALUES ({marks})", *data.values())
	return first('SELECT LAST_INSERT_ID() AS id')['id']


# Names for the select boxes. A contract form also shows who is free.
def references(table):
	driver, team = "CONCAT(d.name, ' (', d.license_no, ')')", 't.name'
	if table == 'contract':
		driver = f"CONCAT(d.name, ' · ', COALESCE((SELECT t.name FROM contract c JOIN team t USING (team_id) WHERE c.driver_id = d.driver_id AND {TODAY}), 'no contract today'))"
		team = f"CONCAT(t.name, ' · ', (SELECT COUNT(*) FROM contract c WHERE c.team_id = t.team_id AND c.role = 'race' AND {TODAY}), ' of 2 race drivers')"
	return {
		'driver_id': f'SELECT d.driver_id AS id, {driver} AS name FROM driver d ORDER BY d.name',
		'team_id': f'SELECT t.team_id AS id, {team} AS name FROM team t ORDER BY t.name',
		'track_id': 'SELECT track_id AS id, name FROM track ORDER BY name',
		'season_id': 'SELECT season_id AS id, year AS name FROM season ORDER BY year DESC',
	}


# Input fields for the form template
def form_fields(table, fields, values, existing):
	inputs = []
	queries = references(table)
	for field in fields:
		if field in NUMBERS or field.endswith('_id'):
			kind = 'number'
		elif field.endswith('_date') or field == 'date_of_birth':
			kind = 'date'
		else:
			kind = 'text'
		options = [(choice, label(choice)) for choice in CHOICES.get((table, field), [])]
		if field in queries:
			options = [('', 'Choose ' + field[:-3] if table != 'app_user' else 'No team')]
			options += [(item['id'], item['name']) for item in sql(queries[field])]
		inputs.append({
			'name': field, 'label': label(field), 'type': kind,
			'required': (table, field) not in OPTIONAL,
			'value': values.get(field),
			'options': options,
		})
	if table == 'app_user':
		inputs.append({'name': 'password', 'label': 'New password', 'type': 'password', 'required': not existing})
	return inputs


# Delete
@bp.post('/<entity>/<int:row_id>/delete')
@require_role('admin')
def delete(entity, row_id):
	table, key, _ = get_entity(entity)
	get_row(entity, row_id)
	sql(f'DELETE FROM {table} WHERE {key} = %s', row_id)
	flash('Record deleted', 'success')
	return redirect(return_path(url_for('admin.records', entity=entity)))
