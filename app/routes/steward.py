# Race results, penalties and finalization
from flask import Blueprint, abort, flash, g, redirect, request

from ..auth import require_role
from ..db import first, sql
from .common import get_race, show

bp = Blueprint('steward', __name__, url_prefix='/steward/races/<int:race_id>')

RESULT_FIELDS = ['team_id', 'status', 'grid_pos', 'laps_completed',
	'total_time_ms', 'quali_time_ms', 'quali_pos']


# Race results
@bp.route('/results', methods=['GET', 'POST'])
@require_role('steward')
def results(race_id):
	race = get_race(race_id)
	if request.method == 'POST':
		if request.form['action'] == 'complete':
			if race['status'] != 'scheduled':
				abort(409)
			sql("UPDATE race SET status = 'completed' WHERE race_id = %s", race_id)
			flash('Race marked completed', 'success')
		else:
			save_result(race_id)
			flash('Result saved', 'success')
		return redirect(request.path)
	return show('steward_results', race=race,
		teams=sql('SELECT team_id, name FROM team ORDER BY name'),
		drivers=sql('SELECT driver_id, name FROM driver ORDER BY name'),
		rows=sql("""
			SELECT rr.*, d.name AS driver_name, t.name AS team_name
			FROM race_result rr
			JOIN driver d USING (driver_id)
			JOIN team t USING (team_id)
			WHERE race_id = %s""", race_id))


# Column names come from RESULT_FIELDS, never from the request
def save_result(race_id):
	driver = request.form['driver_id']
	values = [request.form.get(field) or None for field in RESULT_FIELDS]
	if first('SELECT 1 FROM race_result WHERE race_id = %s AND driver_id = %s', race_id, driver):
		changes = ', '.join(field + ' = %s' for field in RESULT_FIELDS)
		sql(f'UPDATE race_result SET {changes} WHERE race_id = %s AND driver_id = %s', *values, race_id, driver)
	else:
		columns = ', '.join(['race_id', 'driver_id'] + RESULT_FIELDS)
		marks = ', '.join(['%s'] * (len(RESULT_FIELDS) + 2))
		sql(f'INSERT INTO race_result ({columns}) VALUES ({marks})', race_id, driver, *values)


# Penalties and finalization
@bp.route('/penalties', methods=['GET', 'POST'])
@require_role('steward')
def penalties(race_id):
	race = get_race(race_id)
	if request.method == 'POST':
		form = request.form
		if form['action'] == 'finalize':
			sql('CALL sp_finalize_race(%s)', race_id)
			flash('Race finalized', 'success')
		else:
			# @p and @b receive the new penalty ID and ban ID
			sql('CALL sp_record_penalty(%s, %s, %s, %s, %s, %s, %s, @p, @b)',
				race_id, form['driver_id'], g.user['user_id'], form['description'],
				form['time_penalty_s'], form['penalty_points'], int('is_dsq' in form))
			ban = first('SELECT banned_race_id FROM driver_ban WHERE ban_id = @b')
			flash('Penalty recorded' + (f" · Banned from race {ban['banned_race_id']}" if ban else ''), 'success')
		return redirect(request.path)
	return show('steward_penalty', race=race,
		penalties=sql("""
			SELECT p.*, d.name AS driver_name
			FROM penalty p JOIN driver d USING (driver_id)
			WHERE race_id = %s ORDER BY penalty_id""", race_id),
		drivers=sql("""
			SELECT d.driver_id, d.name
			FROM driver d JOIN race_result rr USING (driver_id)
			WHERE race_id = %s ORDER BY d.name""", race_id))
