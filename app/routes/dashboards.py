# Pages with charts: standings and cost cap
from flask import Blueprint, redirect, request, url_for

from ..auth import require_role
from ..db import sql
from .common import current_season, get_seasons, show

bp = Blueprint('dashboards', __name__)


# Championship standings
@bp.route('/standings', methods=['GET', 'POST'])
def standings():
	if request.method == 'POST':
		return redirect(url_for('dashboards.standings', season_id=request.form.get('season_id', type=int)))
	seasons = get_seasons()
	season = current_season(seasons)
	# Show each driver's most recent finalized constructor in this season.
	drivers = sql("""
		WITH entries AS (
			SELECT rr.driver_id, rr.team_id, t.name AS team_name,
			       ROW_NUMBER() OVER (PARTITION BY rr.driver_id ORDER BY r.race_date DESC) AS latest
			FROM race_result rr JOIN race r USING (race_id) JOIN team t USING (team_id)
			WHERE r.season_id = %s AND r.status = 'finalized'
		)
		SELECT s.*, e.team_id, e.team_name
		FROM v_driver_standings s JOIN entries e USING (driver_id)
		WHERE s.season_id = %s AND e.latest = 1
		ORDER BY s.standing, s.driver_id""", season, season)
	progress = sql("""
		SELECT COUNT(*) AS rounds, COUNT(CASE WHEN status='finalized' THEN 1 END) AS finalized
		FROM race WHERE season_id = %s""", season)[0]
	teams = sql("""
		SELECT s.*, p.avg_pit_ms
		FROM v_constructor_standings s
		LEFT JOIN v_avg_pit_stop_by_team p USING (season_id, team_id)
		WHERE s.season_id = %s ORDER BY standing, s.team_id""", season)
	return show('standings', seasons=seasons, season=season, drivers=drivers, teams=teams, progress=progress)


# Spending of all teams against the cap
@bp.get('/steward/cost-cap')
@require_role('steward')
def cost_cap():
	seasons = get_seasons()
	season = current_season(seasons)
	return show('steward_costcap', seasons=seasons, season=season, rows=sql("""
		SELECT * FROM v_cost_cap_status
		WHERE season_id = %s ORDER BY team_id""", season))
