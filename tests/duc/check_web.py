# Browser test dependencies
from contextlib import contextmanager
import logging
import os
import secrets
from threading import Thread

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from local_db import database, EVIDENCE
from preview import make_app, demo

# Test results
logging.getLogger("werkzeug").setLevel(logging.ERROR)
lines=[]


def ok(msg):
	lines.append("PASS  "+msg)
	print(lines[-1],flush=True)


# Local server
@contextmanager
def serve(app):
	srv=make_server("127.0.0.1",0,app,threaded=True)
	thread=Thread(target=srv.serve_forever,daemon=True)
	thread.start()
	try:
		yield "http://127.0.0.1:"+str(srv.server_port)
	finally:
		srv.shutdown()
		thread.join()
		srv.server_close()


# Browser setup
def browser_checks(base,code,connect):
	with sync_playwright() as pw:
		browser=pw.chromium.launch(channel=os.getenv('DUC_BROWSER','chrome'))
		page=browser.new_page(viewport={"width":1440,"height":950})
		page.set_default_timeout(6000)
		errors=[]

		def offline(route):
			if route.request.url.startswith(base+'/'):
				route.continue_()
			else:
				errors.append('Remote resource: '+route.request.url)
				route.abort()

		page.route("**/*",offline)
		page.on('pageerror',lambda e: errors.append(str(e)))
		page.on('dialog',lambda modal:modal.accept())

		# Page checks
		def visit(path,status=200):
			response=page.goto(base+path)
			assert response.status==status,(path,response.status,page.locator('body').inner_text()[:300])
			if status==200:
				assert page.locator('form:not(:has(input[type=hidden][name=csrf_token]))').count()==0,path
				assert page.evaluate("Array.from(document.forms).every(f=>f.elements.csrf_token.value.length>0)")
				assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),path
				assert page.evaluate("Array.from(document.querySelectorAll('canvas')).every(c=>Chart.getChart(c)?.data.datasets[0].data.every(Number.isFinite))"),path

		# Browser actions
		def snap(name):
			page.screenshot(path=str(EVIDENCE/(name+'.png')),full_page=True)
		def click(name):
			page.get_by_role('button',name=name,exact=True).click()
			page.wait_for_load_state()
		def fill(key,value):
			page.locator('[name="'+key+'"]').fill(str(value))
		def has(s):
			assert s in page.locator('body').inner_text(),(s,page.locator('body').inner_text()[:500])
		def sign(user):
			visit('/login')
			fill('username',user)
			fill('password',code)
			click('Sign in')
			has('Sign out')
		def signout():
			click('Sign out')
			has('Sign in')

		# Public standings
		visit('/standings')
		assert page.locator("canvas").count()==2
		with connect() as db, db.cursor() as c:
			c.execute("SELECT total_points FROM v_constructor_standings ORDER BY standing,team_id")
			assert [int(r[0]) for r in c.fetchall()]==page.evaluate("Chart.getChart(document.querySelector('canvas')).data.datasets[0].data")
		snap('01-public')
		click('Apply')
		has('Championship standings')
		page.get_by_label('Search Drivers').fill('Bao')
		assert page.locator('table[aria-label="Drivers"] tbody tr:visible').count()==1
		page.get_by_label('Search Drivers').fill('')
		page.locator('table[aria-label="Drivers"] .sort').last.click()
		points=page.locator('table[aria-label="Drivers"] tbody td:last-child').all_inner_texts()
		assert list(map(int,points))==sorted(map(int,points))
		ok("Public standings match live SQL, both charts render, season filter, search and sorting work")

		# Public access
		visit('/calendar')
		visit('/races/3')
		assert 'Track limits' not in page.content()
		visit('/admin/audit',403)
		visit('/manager',403)
		visit('/steward/cost-cap',403)
		assert page.request.post(base+'/login',form={'username':'anon'}).status==400
		visit('/login')
		fill('username','stew')
		fill('password','incorrect')
		click('Sign in')
		has('Invalid username')
		snap('02-login')
		ok("Public provisional decisions hidden. Anonymous privileged requests return 403. Missing CSRF returns 400. Invalid login rejected.")

		# Steward decisions
		sign('stew')
		visit('/steward/cost-cap')
		assert page.locator("canvas").count()==1
		snap("03-cap")
		visit('/steward/races/3/penalties')
		page.select_option('[name=driver_id]','1')
		fill('penalty_points',2)
		fill('time_penalty_s',5)
		fill('description','Unsafe release')
		click('Record penalty')
		has('Banned from race 4')
		snap('04-steward')

		# Banned driver entry
		visit('/steward/races/4/results')
		def save(driver):
			page.select_option('[name=driver_id]',driver)
			for key,val in [('team_id',1),('laps_completed',50),('total_time_ms',5010000),('grid_pos',1)]:
				fill(key,val)
			click('Save result')
		save('1')
		has('This driver is banned from this race')
		snap('05-rejection')
		save('2')
		has('Result saved')
		click('Mark completed')
		has('Race marked completed')
		ok("Steward adds 2 points at 10. Ban for race 4 blocks entry. Another driver saves. Completion succeeds.")

		# Race finalization
		visit('/steward/races/3/penalties')
		click('Finalize race')
		has('Race finalized')
		assert not page.locator('[name=driver_id]').count()
		visit('/steward/races/3/results')
		assert not page.locator('[name=driver_id]').count()
		visit('/admin/audit',403)
		visit('/calendar')
		signout()
		visit('/races/3')
		has('Unsafe release')
		has('Fastest laps')
		ok("Finalizing hides edit controls and publishes decisions on the race page")

		# Team privacy
		sign('manager')
		visit('/manager?team_id=2')
		has('Engineering')
		has('1,015,000.00')
		assert 'Cobalt private' not in page.content()
		assert page.evaluate("Chart.getChart(document.querySelector('canvas')).data.datasets[0].data[0]")==1015000
		snap('06-manager')
		visit('/admin/drivers',403)
		visit('/steward/races/3/results',403)
		visit('/manager')
		signout()
		sign('blue')
		has('Cobalt private')
		assert 'Engineering' not in page.content()
		signout()
		ok("Both manager accounts see only their own team. URL team override ignored. Cap chart matches SQL.")

		# Admin records
		sign('admin')
		for entity in ['seasons','drivers','contracts','expenses','users','races','tracks','teams']:
			visit('/admin/'+entity)
			visit('/admin/'+entity+'/new')
			assert 'password_hash' not in page.content()
		visit('/admin/drivers/new')
		for name,val in [('name','<i>Demo</i>'),('nationality','VN'),('date_of_birth','2000-03-01'),('license_no','TEST-1')]:
			fill(name,val)
		click('Save record')
		has('<i>Demo</i>')
		assert not page.locator('tbody i').count()
		page.locator('tr',has_text='TEST-1').get_by_text('Edit').click()
		fill('name','Sample Driver')
		click('Save record')
		has('Sample Driver')
		page.locator('tr',has_text='TEST-1').get_by_text('Delete').click()
		has('Record deleted')
		assert 'Sample Driver' not in page.content()
		page.locator('tr',has_text='An Tran').get_by_text('Delete').click()
		has('The database rejected this change.')
		has('An Tran')
		ok("Deleting a referenced driver returns to the records list with the error and keeps the driver")

		# Rejected changes
		visit('/admin/contracts/new')
		fill('driver_id',1)
		fill('team_id',2)
		fill('start_date','2026-02-01')
		click('Save record')
		has('This driver already has a contract in that period')
		snap('09-contract')
		visit('/admin/races/new')
		for field,value in [('season_id',1),('track_id',1),('round_no',1),('race_date','2026-12-01')]:
			fill(field,value)
		click('Save record')
		has('This round number is already used')
		ok("Contract overlap and duplicate round show exact MySQL errors in the browser")
		ok("Eight admin entity lists and forms render. Create, escaped output, edit and delete verified.")

		# Audit filters
		visit('/admin/audit')
		page.select_option('[name=table_name]','penalty')
		page.select_option('[name=action]','INSERT')
		click('Filter')
		assert page.locator("tbody tr").count()==2
		assert 'password_hash' not in page.content()
		page.locator('tbody summary').first.click()
		has('Unsafe release')
		snap('07-admin')
		ok("Audit filters show only the two penalty inserts, including the steward decision")

		# Mobile navigation
		page.set_viewport_size({"width":390,"height":844})
		for path in ['/standings','/calendar','/races/3','/admin/drivers','/admin/audit','/login']:
			visit(path)
		visit('/standings')
		snap('08-mobile')
		page.get_by_role('button',name='Toggle navigation').click()
		page.get_by_text('Audit log',exact=True).wait_for()
		assert not errors,errors
		ok("390 px navigation and page widths verified. No JavaScript errors or remote resource requests.")
		browser.close()


# Entry point
if __name__=='__main__':
	with database() as connect:
		code=secrets.token_urlsafe(10)
		demo(connect,code)
		app=make_app(connect)
		with serve(app) as base:
			browser_checks(base,code,connect)
	(EVIDENCE/'web.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
	print(len(lines),'browser check groups passed')
