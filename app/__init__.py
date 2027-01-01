# Flask application
from datetime import timedelta
import os

from flask import Flask, flash, redirect, request
from flask_wtf.csrf import CSRFProtect
from mysql.connector import Error as MySQLError

from . import auth, db
from .routes import admin, dashboards, manager, public, steward
from .routes.common import GENERIC_ERROR, explain, race_time


def create_app():
	app = Flask(__name__)

	# A fixed key keeps sessions valid after a restart and across workers
	app.secret_key = os.environ.get('SECRET_KEY')
	if not app.secret_key:
		raise RuntimeError('SECRET_KEY is not set. Copy docker/.env.example to docker/.env and fill it in.')
	app.config.update(
		SESSION_COOKIE_HTTPONLY=True,
		SESSION_COOKIE_SAMESITE='Lax',
		PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
	)
	CSRFProtect(app)
	app.add_template_filter(race_time)

	# User and database connection of each request
	app.before_request(auth.load_user)
	app.teardown_request(db.close)

	for module in (auth, public, dashboards, steward, manager, admin):
		app.register_blueprint(module.bp)
	app.cli.add_command(auth.create_user)

	# League rules and common constraint errors are explained to the user.
	# Any other database error is logged and hidden.
	@app.errorhandler(MySQLError)
	def database_error(error):
		if request.method != 'POST':
			raise error
		if not explain(error):
			app.logger.error('Database error on %s: %s', request.path, error)
		flash(explain(error) or GENERIC_ERROR, 'error')
		target = request.path.rsplit('/', 1)[0] if request.path.endswith('/delete') else request.path
		return redirect(target, 303)

	return app
