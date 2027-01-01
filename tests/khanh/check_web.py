# Runs the demo through the website, then resets; needs the website running
import http.cookiejar
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import bcrypt

ROOT = Path(__file__).resolve().parents[2]
URL = os.environ.get('RLMS_URL', 'http://localhost:5000')
PASSWORD = 'temporary-web-check'
failures = []


# Helpers
def check(name, good, detail=''):
	print(('PASS ' if good else 'FAIL ') + name + (f'  [{detail}]' if detail else ''))
	if not good:
		failures.append(name)


def compose(command, *options):
	p = subprocess.run(['docker', 'compose', '-f', 'docker/docker-compose.yml', 'exec', '-T', *options, 'db', 'sh', '-c', command],
		cwd=ROOT, capture_output=True, text=True)
	if p.returncode:
		raise SystemExit(p.stderr)
	return p.stdout.strip()


def sql(text):
	return compose(f'MYSQL_PWD=$MYSQL_ROOT_PASSWORD mysql -uroot -N rlms -e "{text}"')


def reset():
	compose('MYSQL_PWD=$MYSQL_ROOT_PASSWORD mysql -uroot < demo/demo_reset.sql', '-w', '/docker-entrypoint-initdb.d')


def state():
	return sql('CHECKSUM TABLE season, track, team, driver, points_scheme, app_user, contract, race, '
		'expense, race_result, lap, penalty, driver_ban, audit_log')


# One browser with its own cookies
class Browser:
	def __init__(self):
		self.jar = http.cookiejar.CookieJar()
		self.web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
		self.token = ''

	def open(self, path, data=None):
		body = urllib.parse.urlencode(data).encode() if data is not None else None
		try:
			r = self.web.open(URL + path, body)
			code, url, page = r.status, r.url, r.read().decode()
		except urllib.error.HTTPError as e:
			code, url, page = e.code, e.url, e.read().decode()
		found = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page)
		self.token = found[1] if found else self.token
		return code, url.removeprefix(URL), page

	def post(self, path, **data):
		return self.open(path, {'csrf_token': self.token, **data})

	def login(self, name, password=PASSWORD):
		self.open('/login')
		return self.post('/login', username=name, password=password)


reset()
start = state()
try:
	# Temporary accounts, removed by the reset
	hashed = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt()).decode().replace('$', '\\$')
	sql("INSERT INTO app_user (user_id, username, password_hash, role, team_id) VALUES "
		+ ', '.join(f"({i}, '{n}', '{hashed}', '{r}', {t})" for i, n, r, t in
			[(101, 'check_steward', 'steward', 'NULL'), (102, 'check_manager', 'manager', 3),
			(103, 'check_admin', 'admin', 'NULL')]))

	# Visitors
	visitor = Browser()
	for path in ('/standings', '/calendar', '/races/29', '/login'):
		check(f'visitor opens {path}', visitor.open(path)[0] == 200)
	dates = re.findall(r'class="c-race_date"[^>]*>\s*(\d{4}-\d\d-\d\d)', visitor.open('/calendar')[2])
	check('calendar lists the latest race first', len(dates) > 1 and dates == sorted(dates, reverse=True), str(dates[:2]))
	check('car shows no text or external image', not re.search('<text|<image|href="(?!#)', visitor.open('/static/car.svg')[2]))
	for path in ('/manager', '/steward/cost-cap', '/admin/drivers'):
		code = visitor.open(path)[0]
		check(f'visitor refused {path}', code == 403, str(code))

	# Login failures, CSRF and cookie flags
	bad = [Browser().login(n, 'wrong-password')[2] for n in ('check_steward', 'no_such_user')]
	check('wrong password and unknown user get one message', all('Invalid username or password' in p for p in bad))
	code = Browser().open('/login', {'username': 'check_admin', 'password': PASSWORD})[0]
	check('form without CSRF token is rejected', code == 400, str(code))

	# Steward: the live demo
	steward = Browser()
	check('steward lands on race control', steward.login('check_steward')[1] == '/steward')
	cookie = next(c for c in steward.jar if c.name == 'session')
	check('cookie is HttpOnly and SameSite=Lax', cookie.has_nonstandard_attr('HttpOnly')
		and cookie.get_nonstandard_attr('SameSite') == 'Lax')
	check('steward sees cost cap', steward.open('/steward/cost-cap')[0] == 200)
	steward.open('/steward/races/29/penalties')
	page = steward.post('/steward/races/29/penalties', action='penalty', driver_id=3, description='Causing a collision',
		time_penalty_s=5, penalty_points=2)[2]
	check('penalty bans the driver from race 30', 'Banned from round 10, Lago Verde' in page)
	steward.open('/steward/races/30/results')
	page = steward.post('/steward/races/30/results', action='save', driver_id=3, team_id=2, status='dns')[2]
	check('banned result is refused on the page', 'This driver is banned from this race' in page)
	steward.open('/steward/races/29/penalties')
	page = steward.post('/steward/races/29/penalties', action='finalize')[2]
	check('race 29 is finalized', 'Race finalized' in page)
	row = sql("SELECT app_user_id, db_account FROM audit_log WHERE table_name='penalty' ORDER BY log_id DESC LIMIT 1")
	check('audit log names the user and the account', row.startswith('101\trlms_steward@'), row.replace('\t', ' '))

	# Manager sees only one team
	manager = Browser()
	check('manager lands on the overview', manager.login('check_manager')[1] == '/manager')
	strip = lambda p: re.sub(r'value="[^"]{40,}"', '', p)
	check('team in the address is ignored',
		strip(manager.open('/manager')[2]) == strip(manager.open('/manager?team_id=5')[2]))
	check('manager refused admin pages', manager.open('/admin/drivers')[0] == 403)

	# Admin
	admin = Browser()
	check('admin lands on the overview', admin.login('check_admin')[1] == '/admin')
	check('admin reads the audit log', admin.open('/admin/audit')[0] == 200)
finally:
	# The documented Compose reset
	reset()
	check('reset restores the starting data', state() == start)

print(f'\n{len(failures)} failing')
sys.exit(bool(failures))
