# Race control, results, penalties and finalization
from flask import Blueprint, abort, flash, g, redirect, request, url_for
from mysql.connector import Error as MySQLError

from ..auth import require_role
from ..db import first, sql
from .common import (RACE, explain, get_race, get_seasons, parse_time, race_entries, race_steps,
	race_time, show)

bp = Blueprint('steward', __name__, url_prefix='/steward')

RESULT_FIELDS = ['team_id', 'status', 'grid_pos', 'laps_completed',
	'total_time_ms', 'quali_time_ms', 'quali_pos']
TIMES = {'total_time_ms', 'quali_time_ms'}


# Start page: what needs a decision now
@bp.get('')
@require_role('steward')
def control():
	# Rounds that were raced but not locked, then the next one
	races = sql(RACE + """
		WHERE r.status = 'completed' OR (r.status = 'scheduled' AND r.race_date <= CURDATE())
		ORDER BY r.race_date""")
	upcoming = first(RACE + " WHERE r.status = 'scheduled' AND r.race_date > CURDATE() ORDER BY r.race_date LIMIT 1")
	for race in races + ([upcoming] if upcoming else []):
		race['steps'] = race_steps(race['race_id'])
	seasons = get_seasons()
	season = seasons[0]['season_id'] if seasons else 0
	return show('steward_home', races=races, upcoming=upcoming,
		risks=sql("""
			SELECT driver_id, driver_name, active_points FROM v_driver_active_points
			WHERE active_points > 0 ORDER BY active_points DESC, driver_name LIMIT 6"""),
		bans=sql("""
			SELECT d.name AS driver_name, r.race_id, r.round_no, t.name AS track_name, r.race_date
			FROM driver_ban b
			JOIN penalty p USING (penalty_id)
			JOIN driver d USING (driver_id)
			JOIN race r ON r.race_id = b.banned_race_id
			JOIN track t USING (track_id)
			WHERE b.status = 'scheduled' ORDER BY r.race_date"""),
		year=seasons[0]['year'] if seasons else None,
		breaches=sql("""
			SELECT * FROM v_cost_cap_status
			WHERE season_id = %s AND breach <> 'within_cap'
			ORDER BY points_deduction DESC, team_name""", season))


# Step 1: race results
@bp.route('/races/<int:race_id>/results', methods=['GET', 'POST'])
@require_role('steward')
def results(race_id):
	race = get_race(race_id)
	rejected = None
	if request.method == 'POST':
		if request.form['action'] == 'complete':
			if race['status'] != 'scheduled':
				abort(409)
			sql("UPDATE race SET status = 'completed' WHERE race_id = %s", race_id)
			flash('Race marked completed', 'success')
			return redirect(url_for('steward.penalties', race_id=race_id))
		try:
			save_result(race_id)
		except (ValueError, MySQLError) as error:
			if not explain(error):
				raise
			flash(explain(error), 'error')
			rejected = request.form
		else:
			# Without a driver in the address, the page opens the next missing one
			name = first('SELECT name FROM driver WHERE driver_id = %s', request.form['driver_id'])['name']
			flash(f'Result saved for {name}', 'success')
			return redirect(request.path)

	entries = race_entries(race_id)
	chosen = request.form.get('driver_id', type=int) if rejected else request.args.get('driver_id', type=int)
	if not chosen:
		chosen = next((row['driver_id'] for row in entries if row['missing']), None)
	saved = next((row for row in entries if row['driver_id'] == chosen), {})
	# The form shows times as text, and a rejected form keeps what was typed
	values = rejected or {**saved, **{field: race_time(saved.get(field)) for field in TIMES}}
	return show('steward_results', race=race, steps=race_steps(race_id, entries), entries=entries,
		chosen=chosen, saved=saved, values=values,
		teams=sql('SELECT team_id, name FROM team ORDER BY name'),
		drivers=sql('SELECT driver_id, name FROM driver ORDER BY name')), 422 if rejected else 200


# Column names come from RESULT_FIELDS, never from the request
def save_result(race_id):
	driver = request.form['driver_id']
	values = [parse_time(request.form.get(field)) if field in TIMES else request.form.get(field) or None
		for field in RESULT_FIELDS]
	if first('SELECT 1 FROM race_result WHERE race_id = %s AND driver_id = %s', race_id, driver):
		changes = ', '.join(field + ' = %s' for field in RESULT_FIELDS)
		sql(f'UPDATE race_result SET {changes} WHERE race_id = %s AND driver_id = %s', *values, race_id, driver)
	else:
		columns = ', '.join(['race_id', 'driver_id'] + RESULT_FIELDS)
		marks = ', '.join(['%s'] * (len(RESULT_FIELDS) + 2))
		sql(f'INSERT INTO race_result ({columns}) VALUES ({marks})', race_id, driver, *values)


# Step 2: penalties. Finalization is also sent here, from the review page.
@bp.route('/races/<int:race_id>/penalties', methods=['GET', 'POST'])
@require_role('steward')
def penalties(race_id):
	race = get_race(race_id)
	rejected = None
	if request.method == 'POST':
		if request.form['action'] == 'finalize':
			sql('CALL sp_finalize_race(%s)', race_id)
			flash('Race finalized', 'success')
			return redirect(url_for('public.race', race_id=race_id))
		try:
			flash(record_penalty(race_id), 'success')
			return redirect(request.path)
		except MySQLError as error:
			if not explain(error):
				raise
			flash(explain(error), 'error')
			rejected = request.form

	drivers = sql("""
		SELECT d.driver_id, d.name AS driver_name, t.team_id, t.name AS team_name,
		       v.provisional_pos AS position, IF(v.is_dsq, 'dsq', v.status) AS status, a.active_points,
		       (SELECT CONCAT('round ', r.round_no, ' · ', k.name)
		        FROM driver_ban b JOIN penalty p USING (penalty_id)
		        JOIN race r ON r.race_id = b.banned_race_id JOIN track k USING (track_id)
		        WHERE p.driver_id = d.driver_id AND b.status = 'scheduled' LIMIT 1) AS next_ban
		FROM v_race_classification v
		JOIN driver d USING (driver_id)
		JOIN team t USING (team_id)
		JOIN v_driver_active_points a USING (driver_id)
		WHERE v.race_id = %s
		ORDER BY v.provisional_pos IS NULL, v.provisional_pos, d.name""", race_id)
	chosen = request.form.get('driver_id', type=int) if rejected else request.args.get('driver_id', type=int)
	return show('steward_penalty', race=race, steps=race_steps(race_id), drivers=drivers,
		chosen=chosen, values=rejected or {},
		penalties=sql("""
			SELECT p.*, d.name AS driver_name
			FROM penalty p JOIN driver d USING (driver_id)
			WHERE race_id = %s ORDER BY penalty_id""", race_id)), 422 if rejected else 200


def record_penalty(race_id):
	form = request.form
	# @p and @b receive the new penalty ID and ban ID
	sql('CALL sp_record_penalty(%s, %s, %s, %s, %s, %s, %s, @p, @b)',
		race_id, form['driver_id'], g.user['user_id'], form['description'],
		form['time_penalty_s'], form['penalty_points'], int('is_dsq' in form))
	ban = first("""
		SELECT r.round_no, t.name FROM driver_ban b
		JOIN race r ON r.race_id = b.banned_race_id JOIN track t USING (track_id)
		WHERE b.ban_id = @b""")
	return 'Penalty recorded' + (f" · Banned from round {ban['round_no']}, {ban['name']}" if ban else '')
