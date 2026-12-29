# Helpers shared by the routes
from flask import abort, g, render_template, request

from ..db import first, sql

RACE = 'SELECT r.*, t.name AS track_name FROM race r JOIN track t USING (track_id)'


def show(template, **data):
	return render_template(template + '.html', current_user=g.user, **data)


def get_race(race_id):
	return first(RACE + ' WHERE race_id = %s', race_id) or abort(404)


# Newest season that has started comes first
def get_seasons():
	return sql('SELECT season_id, year FROM season ORDER BY start_date <= CURDATE() DESC, year DESC')


# Season from ?season_id=, otherwise the newest one that has started
def current_season(seasons):
	return request.args.get('season_id', type=int) or (seasons[0]['season_id'] if seasons else 0)
