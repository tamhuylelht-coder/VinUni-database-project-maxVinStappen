# Login, sessions and role checks
from contextlib import closing
from functools import wraps

import bcrypt
import click
from flask import Blueprint, abort, flash, g, redirect, request, session

from ..db import connect, run
from ..routes.common import show

bp = Blueprint('auth', __name__)

HOME = {'admin': '/admin/drivers', 'manager': '/manager', 'steward': '/calendar'}
# bcrypt reads at most 72 bytes
MIN_PASSWORD, MAX_PASSWORD = 8, 72
# Checked when the username is unknown, so both failures take equally long
UNKNOWN_USER = bcrypt.hashpw(b'unknown user', bcrypt.gensalt())


# Passwords
def hash_password(password):
	return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def valid_length(password):
	return MIN_PASSWORD <= len(password.encode()) <= MAX_PASSWORD


# rlms_auth is the only non-admin account that can read app_user
def find_user(condition, value):
	with closing(connect('auth')) as con:
		rows = run(con, 'SELECT user_id, username, password_hash, role, team_id FROM app_user WHERE '
			+ {'id': 'user_id = %s', 'name': 'username = %s'}[condition], value)
	return rows[0] if rows else None


# The cookie holds only the user ID. Role and team are read again on each
# request, so a changed or deleted account takes effect immediately.
def load_user():
	g.user = {}
	if request.endpoint != 'static' and 'uid' in session:
		g.user = find_user('id', session['uid']) or {}
		g.user.pop('password_hash', None)


# Role check for protected routes
def require_role(*roles):
	def guard(view):
		@wraps(view)
		def checked(*args, **kwargs):
			if g.user.get('role') not in roles:
				abort(403)
			return view(*args, **kwargs)
		return checked
	return guard


# Sign-in
@bp.route('/login', methods=['GET', 'POST'])
def login():
	if request.method == 'POST':
		password = request.form['password'].encode()
		user = find_user('name', request.form['username'])
		stored = user['password_hash'].encode() if user else UNKNOWN_USER
		if len(password) <= MAX_PASSWORD and bcrypt.checkpw(password, stored) and user:
			session.clear()
			session.permanent = True  # applies the 30 minute timeout
			session['uid'] = user['user_id']
			return redirect(HOME.get(user['role'], '/standings'))
		flash('Invalid username or password', 'error')
	return show('login')


# Sign-out
@bp.post('/logout')
def logout():
	session.clear()
	return redirect('/standings')


# Command line: create the first account on an empty database
@click.command('create-user')
@click.argument('username')
@click.argument('role', type=click.Choice(['public', 'steward', 'manager', 'admin']))
@click.option('--team-id', type=int, help='Required for a manager.')
@click.password_option()
def create_user(username, role, team_id, password):
	if (role == 'manager') != (team_id is not None):
		raise click.UsageError('Give --team-id for a manager, and only for a manager.')
	if not valid_length(password):
		raise click.UsageError(f'Use a password of {MIN_PASSWORD} to {MAX_PASSWORD} bytes.')
	with closing(connect('admin')) as con:
		run(con, 'INSERT INTO app_user (username, password_hash, role, team_id) VALUES (%s, %s, %s, %s)',
			username, hash_password(password), role, team_id)
	click.echo(f'Created {role} {username}.')
