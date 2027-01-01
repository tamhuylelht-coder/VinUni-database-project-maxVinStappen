# Private overview of one team
from flask import Blueprint, abort, g

from ..auth import require_role
from ..db import first, sql
from .common import current_season, get_seasons, show

bp = Blueprint('manager', __name__)


# MySQL has no row-level security. Every query filters by the team of the
# signed-in user, and a team ID in the request is never read.
@bp.get('/manager')
@require_role('manager')
def overview():
	team = g.user['team_id']
	seasons = get_seasons()
	season = current_season(seasons)
	cap = first('SELECT * FROM v_cost_cap_status WHERE team_id = %s AND season_id = %s', team, season)
	if not cap:
		abort(404)  # no such season
	# The expense views group by calendar date, so filter them by the season's year
	year = next(row['year'] for row in seasons if row['season_id'] == season)
	return show('manager', cap=cap, season=season, seasons=seasons,
		expenses=sql("""
			SELECT * FROM expense
			WHERE team_id = %s AND season_id = %s ORDER BY expense_date""", team, season),
		contracts=sql("""
			SELECT c.*, d.name AS driver_name
			FROM contract c JOIN driver d USING (driver_id)
			WHERE team_id = %s ORDER BY start_date""", team),
		laps=sql("""
			SELECT l.*, d.name AS driver_name, r.round_no, t.name AS track_name
			FROM race_result rr
			JOIN race r USING (race_id)
			JOIN lap l USING (race_id, driver_id)
			JOIN driver d USING (driver_id)
			JOIN track t USING (track_id)
			WHERE rr.team_id = %s AND r.season_id = %s
			ORDER BY r.round_no, l.driver_id, l.lap_no""", team, season),
		annual=sql("""
			SELECT expense_year, total_amount AS amount
			FROM v_team_annual_expense
			WHERE team_id = %s ORDER BY expense_year""", team),
		monthly=sql("""
			SELECT expense_month, total_amount AS amount,
			       SUM(total_amount) OVER (ORDER BY expense_month) AS running
			FROM v_team_monthly_expense
			WHERE team_id = %s AND expense_year = %s ORDER BY expense_month""", team, year),
		daily=sql("""
			SELECT expense_date, total_amount AS amount
			FROM v_team_daily_expense
			WHERE team_id = %s AND YEAR(expense_date) = %s ORDER BY expense_date""", team, year))
