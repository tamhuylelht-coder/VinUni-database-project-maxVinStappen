# Pages open to everyone
from flask import Blueprint, g, redirect

from ..db import sql
from .common import RACE, current_season, get_race, get_seasons, race_steps, show

bp = Blueprint('public', __name__)


@bp.get('/')
def home():
	return redirect('/standings')


# Race calendar
@bp.get('/calendar')
def calendar():
	seasons = get_seasons()
	season = current_season(seasons)
	return show('calendar', seasons=seasons, season=season,
		races=sql(RACE + ' WHERE r.season_id = %s ORDER BY race_date DESC', season))


# Race classification: official order once finalized, provisional before
@bp.get('/races/<int:race_id>')
def race(race_id):
	info = get_race(race_id)
	# Sort by the full expression: points_scheme also has a column named position
	rows = sql("""
		SELECT d.name AS driver_name, t.name AS team_name, t.team_id,
		       v.laps_completed, v.adjusted_time_ms,
		       IF(v.is_dsq, 'dsq', v.status) AS status,
		       IF(r.status = 'finalized', rr.final_pos, v.provisional_pos) AS position,
		       IF(r.status = 'finalized', COALESCE(ps.points, 0), v.provisional_points) AS points
		FROM v_race_classification v
		JOIN race r USING (race_id)
		JOIN race_result rr USING (race_id, driver_id, team_id)
		JOIN driver d USING (driver_id)
		JOIN team t USING (team_id)
		LEFT JOIN points_scheme ps ON ps.position = rr.final_pos
		WHERE v.race_id = %s
		ORDER BY IF(r.status = 'finalized', rr.final_pos, v.provisional_pos) IS NULL,
		         IF(r.status = 'finalized', rr.final_pos, v.provisional_pos), d.name""", race_id)
	fastest = sql("""
		SELECT f.*, d.name AS driver_name
		FROM v_fastest_laps f JOIN driver d USING (driver_id)
		WHERE race_id = %s""", race_id)
	# The view holds finalized races only
	penalties = sql('SELECT * FROM v_final_penalties WHERE race_id = %s', race_id)
	# For stewards this page is the last step of the race workspace
	steps = race_steps(race_id) if g.user.get('role') == 'steward' else None
	return show('race', race=info, rows=rows, fastest=fastest, penalties=penalties, steps=steps)
