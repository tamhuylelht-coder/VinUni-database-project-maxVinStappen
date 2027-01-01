"""Read-only browser checks against the running Flask app with the demo seed.

Install Playwright (see requirements.txt in this directory) and Chrome.
Set RLMS_URL if the app is not at http://127.0.0.1:5000. Set DEMO_PASSWORD
to include privileged pages when the demo accounts share that password.
"""
import os
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


# Exercise the real routes without resetting the DB or changing any records.
BASE = os.getenv('RLMS_URL', 'http://127.0.0.1:5000').rstrip('/')
WIDTHS = (320, 390, 768, 844, 1024, 1440)
ROUTES = {
	'': ['/standings', '/calendar', '/races/28', '/login'],
	'steward': ['/steward', '/calendar', '/races/29', '/steward/races/30/results', '/steward/races/29/results', '/steward/races/29/penalties', '/steward/cost-cap'],
	'manager_cobalt': ['/manager'],
	'admin': ['/admin', '/admin/drivers', '/admin/drivers/3', '/admin/teams/3', '/admin/seasons/3', '/admin/search?q=co', '/admin/audit', '/admin/expenses', '/admin/users/new', '/admin/contracts/new'],
}


def visit(page, path):
	response = page.goto(BASE + path)
	assert response.status == 200, (path, response.status)
	page.evaluate('document.fonts.ready')


def check_layout(page, path):
	visit(page, path)
	for width in WIDTHS:
		page.set_viewport_size({'width': width, 'height': 390 if width == 844 else 900})
		page.evaluate('new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))')
		assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (path, width)
		assert page.evaluate("""[...document.querySelectorAll('canvas')].every(canvas =>
			Chart.getChart(canvas)?.data.datasets.every(series => series.data.every(Number.isFinite)))"""), path
		assert not page.locator('form[method=post]:not(:has(input[name=csrf_token]))').count(), path
	print('PASS', path, WIDTHS)


def run():
	password = os.environ.get('DEMO_PASSWORD')
	with sync_playwright() as pw:
		browser = pw.chromium.launch(channel=os.getenv('DUC_BROWSER', 'chrome'))
		page = browser.new_page(reduced_motion='reduce')
		errors = []
		page.on('pageerror', lambda error: errors.append(str(error)))
		for user, paths in ROUTES.items():
			if user and not password:
				print('SKIP', user, 'requires DEMO_PASSWORD')
				continue
			if user:
				page.context.clear_cookies()
				visit(page, '/login')
				page.fill('[name=username]', user)
				page.fill('[name=password]', password)
				page.get_by_role('button', name='Sign in', exact=True).click()
				page.wait_for_selector('form[action="/logout"]', state='attached')
				assert urlsplit(page.url).path == paths[0]
			for path in paths:
				check_layout(page, path)
			if user == 'manager_cobalt':
				snapshot = page.locator('main').inner_text()
				visit(page, '/manager?team_id=5')
				assert snapshot == page.locator('main').inner_text()
		assert not errors, errors
		browser.close()


if __name__ == '__main__':
	run()
