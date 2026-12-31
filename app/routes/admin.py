# Record management and audit log
from flask import Blueprint, abort, flash, redirect, request, url_for

from ..auth import MAX_PASSWORD, MIN_PASSWORD, hash_password, require_role, valid_length
from ..db import first, sql
from .common import show

bp = Blueprint('admin', __name__, url_prefix='/admin')

# Fixed list of tables and columns. Names in SQL come only from here.
ENTITIES = {
	'seasons': ('season', 'season_id', ['year', 'start_date', 'end_date', 'cost_cap_amount']),
	'tracks': ('track', 'track_id', ['name', 'country', 'length_km', 'laps']),
	'races': ('race', 'race_id', ['season_id', 'track_id', 'round_no', 'race_date']),
	'teams': ('team', 'team_id', ['name', 'base_country', 'founded_year']),
	'drivers': ('driver', 'driver_id', ['name', 'nationality', 'date_of_birth', 'license_no']),
	'contracts': ('contract', 'contract_id', ['driver_id', 'team_id', 'role', 'salary', 'start_date', 'end_date']),
	'expenses': ('expense', 'expense_id', ['team_id', 'season_id', 'category', 'amount', 'expense_date', 'description']),
	'users': ('app_user', 'user_id', ['username', 'role', 'team_id']),
}
CHOICES = {
	('contract', 'role'): ['race', 'reserve'],
	('app_user', 'role'): ['public', 'steward', 'manager', 'admin'],
	('expense', 'category'): ['staff', 'aerodynamics', 'power_unit', 'logistics', 'marketing', 'driver_salary'],
}
OPTIONAL = {('contract', 'salary'), ('contract', 'end_date'), ('expense', 'description'),
	('team', 'founded_year'), ('app_user', 'team_id')}
NUMBERS = {'year', 'founded_year', 'length_km', 'laps', 'round_no', 'amount', 'salary', 'cost_cap_amount'}


def label(field):
	return field.replace('_', ' ').title().replace(' Id', ' ID')


def get_entity(entity):
	return ENTITIES.get(entity) or abort(404)


def get_row(entity, row_id):
	table, key, fields = get_entity(entity)
	return first(f"SELECT {key} AS id, {', '.join(fields)} FROM {table} WHERE {key} = %s", row_id) or abort(404)


# Audit log
@bp.route('/audit', methods=['GET', 'POST'])
@require_role('admin')
def audit():
	if request.method == 'POST':
		return redirect(url_for('admin.audit', table_name=request.form['table_name'], action=request.form['action']))
	table, action = request.args.get('table_name', ''), request.args.get('action', '')
	return show('admin_audit', rows=sql("""
		SELECT * FROM audit_log
		WHERE (%s = '' OR table_name = %s) AND (%s = '' OR action = %s)
		ORDER BY log_id DESC""", table, table, action, action))


# Record list
@bp.get('/<entity>')
@require_role('admin')
def records(entity):
	table, key, fields = get_entity(entity)
	return show('admin_list', title=entity.title(),
		columns=[('id', 'ID')] + [(field, label(field)) for field in fields],
		rows=sql(f"SELECT {key} AS id, {', '.join(fields)} FROM {table} ORDER BY {key}"))


# Add and edit
@bp.route('/<entity>/new', methods=['GET', 'POST'])
@bp.route('/<entity>/<int:row_id>/edit', methods=['GET', 'POST'])
@require_role('admin')
def edit(entity, row_id=None):
	table, key, fields = get_entity(entity)
	row = get_row(entity, row_id) if row_id else {}
	if request.method == 'POST':
		data = {field: request.form.get(field) or None for field in fields}
		if table == 'app_user' and (not row_id or request.form.get('password')):
			password = request.form.get('password', '')
			if not valid_length(password):
				flash(f'Use a password of {MIN_PASSWORD} to {MAX_PASSWORD} bytes.', 'error')
				return redirect(request.path)
			data['password_hash'] = hash_password(password)
		save(table, key, data, row_id)
		flash('Record saved', 'success')
		return redirect(url_for('admin.records', entity=entity))
	return show('admin_form', title=('Edit ' if row_id else 'Add ') + entity[:-1],
		fields=form_fields(table, fields, row))


def save(table, key, data, row_id):
	if row_id:
		changes = ', '.join(field + ' = %s' for field in data)
		sql(f'UPDATE {table} SET {changes} WHERE {key} = %s', *data.values(), row_id)
	elif table == 'race':
		# The procedure checks the calendar and gives a readable message
		sql('CALL sp_schedule_race(%s, %s, %s, %s, @r)', *data.values())
	else:
		marks = ', '.join(['%s'] * len(data))
		sql(f"INSERT INTO {table} ({', '.join(data)}) VALUES ({marks})", *data.values())


# Input fields for the form template
def form_fields(table, fields, row):
	inputs = []
	# Use readable names while keeping numeric keys in submitted values.
	references = {
		'driver_id': 'SELECT driver_id AS id, name FROM driver ORDER BY name',
		'team_id': 'SELECT team_id AS id, name FROM team ORDER BY name',
		'track_id': 'SELECT track_id AS id, name FROM track ORDER BY name',
		'season_id': 'SELECT season_id AS id, year AS name FROM season ORDER BY year DESC',
	}
	for field in fields:
		if field in NUMBERS or field.endswith('_id'):
			kind = 'number'
		elif field.endswith('_date') or field == 'date_of_birth':
			kind = 'date'
		else:
			kind = 'text'
		options = [(choice, label(choice)) for choice in CHOICES.get((table, field), [])]
		if field in references:
			options = [('', 'Choose ' + field[:-3] if table != 'app_user' else 'No team')]
			options += [(item['id'], f"{item['name']} (#{item['id']})") for item in sql(references[field])]
		inputs.append({
			'name': field, 'label': label(field), 'type': kind,
			'step': 'any' if kind == 'number' else None,
			'required': (table, field) not in OPTIONAL,
			'value': row.get(field),
			'options': options,
		})
	if table == 'app_user':
		inputs.append({'name': 'password', 'label': 'New password', 'type': 'password', 'required': not row})
	return inputs


# Delete
@bp.post('/<entity>/<int:row_id>/delete')
@require_role('admin')
def delete(entity, row_id):
	table, key, _ = get_entity(entity)
	get_row(entity, row_id)
	sql(f'DELETE FROM {table} WHERE {key} = %s', row_id)
	flash('Record deleted', 'success')
	return redirect(url_for('admin.records', entity=entity))
