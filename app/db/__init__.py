# Database access: one MySQL account per role, prepared statements only
import os

from flask import abort, g
import mysql.connector


# account is auth, public, steward, manager or admin (see db/08_roles.sh)
def connect(account):
	return mysql.connector.connect(
		host=os.environ.get('DB_HOST', '127.0.0.1'),
		port=int(os.environ.get('DB_PORT', 3306)),
		user='rlms_' + account,
		password=os.environ['RLMS_' + account.upper() + '_PASSWORD'],
		database='rlms',
		autocommit=True,
		connection_timeout=5,
	)


# prepared=True sends the statement and the values to MySQL separately
def run(connection, statement, *values):
	# An ID above the BIGINT limit cannot exist and cannot be sent to MySQL
	if any(isinstance(value, int) and value.bit_length() > 63 for value in values):
		abort(404)
	cursor = connection.cursor(prepared=True, dictionary=True)
	try:
		cursor.execute(statement, values)
		return cursor.fetchall() if cursor.description else []
	finally:
		cursor.close()


# Run a statement as the role of the signed-in user.
# Every request opens its own connection, so @app_user_id cannot leak
# into the request of another user.
def sql(statement, *values):
	if 'db' not in g:
		g.db = connect(g.user.get('role', 'public'))
		run(g.db, 'SET @app_user_id = %s', g.user.get('user_id'))
	return run(g.db, statement, *values)


def first(statement, *values):
	return next(iter(sql(statement, *values)), None)


def close(_error=None):
	connection = g.pop('db', None)
	if connection:
		connection.close()
