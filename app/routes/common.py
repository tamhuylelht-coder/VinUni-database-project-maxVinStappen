# Helpers shared by the routes
import re

from flask import abort, g, render_template, request

from ..db import first, sql

RACE = 'SELECT r.*, t.name AS track_name, t.laps AS track_laps FROM race r JOIN track t USING (track_id)'
TIME = re.compile(r'(?:(\d{1,2}):)?(\d{1,3}):([0-5]?\d)(?:[.,](\d{1,3}))?')
GENERIC_ERROR = 'The database rejected this change.'

# Reasons for constraint errors; anything else stays hidden and is logged
CONSTRAINTS = {
	'uq_season_year': 'There is already a season for this year.',
	'uq_track_name': 'There is already a track with this name.',
	'uq_team_name': 'There is already a team with this name.',
	'uq_driver_license': 'Another driver already has this license number.',
	'uq_user_username': 'This username is already taken.',
	'uq_race_round': 'This round number is already used.',
	'uq_race_track': 'This track is already used this season.',
	'uq_race_date': 'There is already a race on this date.',
	'ck_season_dates': 'The season cannot end before it starts.',
	'ck_contract_dates': 'The contract cannot end before it starts.',
	'ck_result_finished': 'A finished driver needs laps and a race time.',
	'ck_user_team': 'A manager needs a team. Other roles cannot have one.',
}
ERRORS = {
	1264: 'A number is too large for its field.',
	1406: 'A text is too long for its field.',
	1451: 'Other records still use this one, so it cannot be deleted.',
}


def show(template, **data):
	return render_template(template + '.html', current_user=g.user, **data)


# Message for the user, or None when the cause is unexpected
def explain(error):
	if isinstance(error, ValueError):
		return str(error)
	if error.sqlstate == '45000':
		return error.msg
	if error.errno in (1062, 3819):
		for name, message in CONSTRAINTS.items():
			if name in error.msg:
				return message
	return ERRORS.get(error.errno)


# Race times: 4378489 <-> 1:12:58.489
def race_time(value):
	if value is None or value == '':
		return ''
	seconds, ms = divmod(int(value), 1000)
	minutes, seconds = divmod(seconds, 60)
	hours, minutes = divmod(minutes, 60)
	start = f'{hours}:{minutes:02}' if hours else str(minutes)
	return f'{start}:{seconds:02}.{ms:03}'


def parse_time(text):
	text = (text or '').strip()
	if not text:
		return None
	if text.isascii() and text.isdigit():
		return int(text)
	match = TIME.fullmatch(text)
	if not match or (match[1] and int(match[2]) > 59):
		raise ValueError('Write times as 1:12:58.489 or 1:32.345.')
	hours, minutes, seconds, ms = match.groups()
	return ((int(hours or 0) * 60 + int(minutes)) * 60 + int(seconds)) * 1000 + int((ms or '0').ljust(3, '0'))


def get_race(race_id):
	return first(RACE + ' WHERE race_id = %s', race_id) or abort(404)


# Newest season that has started comes first
def get_seasons():
	return sql('SELECT season_id, year FROM season ORDER BY start_date <= CURDATE() DESC, year DESC')


# Season from ?season_id=, otherwise the newest one that has started
def current_season(seasons):
	return request.args.get('season_id', type=int) or (seasons[0]['season_id'] if seasons else 0)


# Drivers under contract on race day, plus anyone who already has a result.
# Stewards only: v_race_entries shows line-ups without salaries.
def race_entries(race_id):
	rows = sql("""
		SELECT d.driver_id, d.name AS driver_name, t.team_id, t.name AS team_name,
		       COALESCE(e.role, 'guest') AS entry, rr.status, rr.grid_pos, rr.laps_completed,
		       rr.total_time_ms, rr.quali_time_ms, rr.quali_pos,
		       EXISTS (SELECT 1 FROM driver_ban b JOIN penalty p USING (penalty_id)
		               WHERE b.banned_race_id = %s AND p.driver_id = d.driver_id) AS banned
		FROM driver d
		LEFT JOIN v_race_entries e ON e.race_id = %s AND e.driver_id = d.driver_id
		LEFT JOIN race_result rr ON rr.race_id = %s AND rr.driver_id = d.driver_id
		JOIN team t ON t.team_id = COALESCE(rr.team_id, e.team_id)
		ORDER BY COALESCE(e.role, 'guest') <> 'race', t.name, d.name""", race_id, race_id, race_id)
	# Reserves are optional, and a banned driver cannot have a result
	for row in rows:
		row['missing'] = row['entry'] == 'race' and not row['status'] and not row['banned']
	return rows


# Progress shown on the three steps of a race
def race_steps(race_id, entries=None):
	entries = race_entries(race_id) if entries is None else entries
	missing = [row['driver_name'] for row in entries if row['missing']]
	recorded = sum(row['status'] is not None for row in entries)
	return {
		'recorded': recorded,
		'expected': recorded + len(missing),
		'missing': missing,
		'penalties': first('SELECT COUNT(*) AS n FROM penalty WHERE race_id = %s', race_id)['n'],
	}
