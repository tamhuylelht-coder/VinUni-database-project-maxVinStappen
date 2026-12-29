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
	drivers = sql("""
		SELECT * FROM v_driver_standings
		WHERE season_id = %s ORDER BY standing, driver_id""", season)
	teams = sql("""
		SELECT s.*, p.avg_pit_ms
		FROM v_constructor_standings s
		LEFT JOIN v_avg_pit_stop_by_team p USING (season_id, team_id)
		WHERE s.season_id = %s ORDER BY standing, s.team_id""", season)
	return show('standings', seasons=seasons, drivers=drivers, teams=teams)


# Spending of all teams against the cap
@bp.get('/steward/cost-cap')
@require_role('steward')
def cost_cap():
	return show('steward_costcap', rows=sql("""
		SELECT * FROM v_cost_cap_status
		WHERE season_id = %s ORDER BY team_id""", current_season(get_seasons())))
