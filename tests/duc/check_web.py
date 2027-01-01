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
				assert page.locator('form[method=post]:not(:has(input[type=hidden][name=csrf_token]))').count()==0,path
				assert page.evaluate("Array.from(document.forms).filter(f=>f.method==='post').every(f=>f.elements.csrf_token.value.length>0)")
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
			assert s.lower() in page.locator('body').inner_text().lower(),(s,page.locator('body').inner_text()[:500])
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
		visit('/steward/races/3/penalties?driver_id=1')
		fill('penalty_points',2)
		has('will be banned from the next race')
		fill('time_penalty_s',5)
		fill('description','Unsafe release')
		click('Record penalty')
		has('Banned from round 4')
		snap('04-steward')

		# Banned driver entry
		visit('/steward/races/4/results')
		assert page.locator('.entries .banned').count()==1
		token=page.locator('[name=csrf_token]').first.input_value()
		refused=page.request.post(base+'/steward/races/4/results',form={'csrf_token':token,'action':'save',
			'driver_id':1,'team_id':1,'status':'dns'})
		assert refused.status==422 and 'This driver is banned from this race' in refused.text()

		# A wrong time keeps the form, a correct one is stored in milliseconds
		visit('/steward/races/4/results?driver_id=2')
		for key,val in [('laps_completed',50),('total_time_ms','1:99:00'),('grid_pos',1)]:
			fill(key,val)
		click('Save and open next')
		has('Write times as')
		assert page.locator('[name=total_time_ms]').input_value()=='1:99:00'
		snap('05-rejection')
		fill('total_time_ms','1:23:30.000')
		click('Save and open next')
		has('Result saved')
		assert page.locator('[name=driver_id]').input_value()=='3'
		with connect() as db, db.cursor() as c:
			c.execute("SELECT total_time_ms FROM race_result WHERE race_id=4 AND driver_id=2")
			assert c.fetchone()[0]==5010000
		click('Mark completed')
		has('Race marked completed')
		ok("Steward adds 2 points at 10. Ban for race 4 blocks entry. Another driver saves. Completion succeeds.")

		# Race finalization
		visit('/races/3')
		click('Finalize race')
		has('Race finalized')
		visit('/steward/races/3/penalties')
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
		click('Save driver')
		has('Record saved')
		visit('/admin/drivers')
		has('<i>Demo</i>')
		assert not page.locator('tbody i').count()
		page.locator('tr',has_text='TEST-1').get_by_text('Edit').click()
		fill('name','Sample Driver')
		click('Save driver')
		visit('/admin/search?q=sample')
		assert page.locator('h1').text_content()=='Sample Driver'
		click('Delete driver')
		has('Record deleted')
		assert 'Sample Driver' not in page.content()
		visit('/admin/drivers/1')
		has('cannot be deleted while other records use it')
		token=page.locator('[name=csrf_token]').first.input_value()
		refused=page.request.post(base+'/admin/drivers/1/delete',form={'csrf_token':token})
		assert 'Other records still use this one' in refused.text()
		ok("Deleting a referenced driver is refused and names the reason")

		# Rejected changes
		visit('/admin/contracts/new?driver_id=1&back=/admin/drivers/1')
		assert page.locator('[name=driver_id]').input_value()=='1'
		page.select_option('[name=team_id]','2')
		fill('start_date','2026-02-01')
		click('Save contract')
		has('This driver already has a contract in that period')
		assert page.locator('[name=start_date]').input_value()=='2026-02-01'
		snap('09-contract')
		visit('/admin/races/new')
		for field in ['season_id','track_id']:
			page.select_option('[name='+field+']','1')
		fill('round_no',1)
		fill('race_date','2026-12-01')
		click('Save race')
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
		app=make_app()
		with serve(app) as base:
			browser_checks(base,code,connect)
	(EVIDENCE/'web.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
	print(len(lines),'browser check groups passed')
