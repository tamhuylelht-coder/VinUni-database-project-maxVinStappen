# Preview dependencies
from functools import wraps
import secrets
import bcrypt
from flask import Flask, abort, request, render_template, session, g, flash, redirect
from flask_wtf.csrf import CSRFProtect
from pymysql import MySQLError
from pymysql.cursors import DictCursor
from local_db import ROOT, database


# Demo accounts and records
def demo(connect, code):
	hashed = bcrypt.hashpw(code.encode(), bcrypt.gensalt()).decode()
	with connect() as con, con.cursor() as c:
		c.execute("UPDATE app_user SET password_hash=%s WHERE user_id=1", (hashed,))
		for username, role, team in [('manager','manager',1),('blue','manager',2),('admin','admin',None)]:
			c.execute("INSERT INTO app_user(username,password_hash,role,team_id) VALUES(%s,%s,%s,%s)",
						(username,hashed,role,team))
		c.execute("SET @app_user_id=4")
		for table, names in [('team',['Ember Racing','Cobalt GP','Alpine Crest','Pacific Apex']),
								('driver',['An Tran','Bao Le','Chi Pham','Diego Costa','Kira Park','Marc Allen']),
								('track',['Hanoi Circuit','Marina Park','North Ridge','Sunset Bay'])]:
			for idx, name in enumerate(names,1):
				if table == 'team' and idx > 2:
					c.execute("INSERT INTO team VALUES(%s,%s,'VN',2020)", (idx,name))
				elif table == 'driver' and idx > 3:
					c.execute("INSERT INTO driver VALUES(%s,%s,'VN','2000-05-10',%s)", (idx,name,'L'+str(idx)))
				else:
					c.execute(f"UPDATE {table} SET name=%s WHERE {table}_id=%s",(name,idx))
		c.execute("INSERT INTO contract(driver_id,team_id,role,start_date,salary) VALUES (1,1,'race','2026-01-01',50000),(2,1,'race','2026-01-01',70000),(3,2,'race','2026-01-01',80000)")
		c.execute("INSERT INTO expense(team_id,season_id,category,amount,expense_date,description) VALUES (1,1,'staff',440000,'2026-01-07','Engineering'),(1,1,'power_unit',575000,'2026-02-10','Power unit'),(2,1,'staff',824000,'2026-02-01','Cobalt private'),(3,1,'staff',913000,'2026-02-01','Factory'),(4,1,'staff',740000,'2026-02-01','Workshop')")
		c.execute("INSERT INTO points_scheme VALUES (4,12),(5,10),(6,8)")
		c.execute("CALL sp_schedule_race(1,4,4,'2026-06-01',@r)")

		# Published and provisional races
		for race in [1,2,3]:
			for driver, team in enumerate([1,1,2,3,4,4],1):
				if race == 1 and driver <= 2:
					continue
				time_ms = 5000000 + ((driver+race*2)%6)*1100
				c.execute("INSERT INTO race_result(race_id,driver_id,team_id,grid_pos,laps_completed,total_time_ms,status) VALUES(%s,%s,%s,%s,50,%s,'finished')",(race,driver,team,driver,time_ms))
			c.execute("INSERT INTO lap SELECT race_id,driver_id,1,92000+driver_id*120,1900+MOD(driver_id*511,1200) FROM race_result WHERE race_id=%s",(race,))
			c.execute("UPDATE race SET status='completed' WHERE race_id=%s",(race,))
			if race < 3:
				c.execute("CALL sp_finalize_race(%s)",(race,))
		c.execute("SET @app_user_id=1")
		c.execute("CALL sp_record_penalty(3,1,1,'Track limits',0,10,0,@p,@b)")


# Flask application
def make_app(connect):
	app = Flask(__name__, template_folder=str(ROOT/'app/templates'), static_folder=str(ROOT/'app/static'))
	app.secret_key = secrets.token_bytes(32)
	CSRFProtect(app)

	# Database connections
	@app.before_request
	def attach():
		if request.endpoint == "static":
			return
		g.db = connect(cursorclass=DictCursor)
		g.user = first("SELECT user_id,username,role,team_id FROM app_user WHERE user_id=%s",session.get('uid')) or {}
		sql("SET @app_user_id=%s",g.user.get('user_id'))

	@app.teardown_request
	def close(_exc):
		if 'db' in g:
			g.db.close()

	# Query and rendering helpers
	def sql(statement,*values):
		with g.db.cursor() as c:
			c.execute(statement,values or None)
			return list(c.fetchall())

	def first(*args):
		return next(iter(sql(*args)),None)

	def show(template,**data):
		return render_template(template+'.html',current_user=g.user,**data)

	# Role checks
	def require(role):
		def guard(fn):
			@wraps(fn)
			def checked(*args,**kwargs):
				if g.user.get('role') != role:
					abort(403)
				return fn(*args,**kwargs)
			return checked
		return guard

	# Database errors
	@app.errorhandler(MySQLError)
	def mysql_error(error):
		if request.method != 'POST':
			raise error
		flash(error.args[1] if error.args[0]==1644 else 'The database rejected this change.', 'error')
		target = request.path.rsplit('/', 2)[0] if request.path.endswith('/delete') else request.path
		return redirect(target,303)

	# Sign-in
	@app.route('/login',methods=['GET','POST'])
	def login():
		if request.method=='POST':
			u=first("SELECT user_id,password_hash,role FROM app_user WHERE username=%s",request.form['username'])
			password = request.form['password'].encode()
			if u and len(password) <= 72 and bcrypt.checkpw(password,u['password_hash'].encode()):
				session.clear()
				session['uid']=u['user_id']
				return redirect({'admin':'/admin/drivers','manager':'/manager','steward':'/calendar'}.get(u['role'],'/standings'))
			flash('Invalid username or password','error')
		return show('login')

	# Sign-out
	@app.post('/logout')
	def logout():
		session.clear()
		return redirect('/standings')

	# Home page
	@app.get('/')
	def home():
		return redirect('/standings')

	# Standings
	@app.route('/standings',methods=['GET','POST'])
	def standings():
		if request.method=='POST':
			return redirect('/standings?season_id='+str(request.form.get('season_id',type=int) or 1))
		seasons=sql("SELECT season_id,year FROM season ORDER BY year DESC")
		sid=request.args.get('season_id',type=int) or (seasons[0]['season_id'] if seasons else 0)
		return show('standings',seasons=seasons,
					drivers=sql("SELECT * FROM v_driver_standings WHERE season_id=%s ORDER BY standing,driver_id",sid),
					teams=sql("SELECT s.*,p.avg_pit_ms FROM v_constructor_standings s LEFT JOIN v_avg_pit_stop_by_team p USING(season_id,team_id) WHERE s.season_id=%s ORDER BY standing,s.team_id",sid))

	# Race queries
	race_info="SELECT r.*, t.name AS track_name FROM race r JOIN track t USING(track_id)"
	decisions="SELECT p.*,d.name AS driver_name FROM penalty p JOIN driver d USING(driver_id) WHERE race_id=%s"
	def get_race(rid):
		return first(race_info+" WHERE race_id=%s",rid) or abort(404)

	# Race calendar
	@app.get('/calendar')
	def calendar():
		return show('calendar',races=sql(race_info+" ORDER BY race_date"))

	# Race classification
	@app.get('/races/<int:rid>')
	def race_page(rid):
		race=get_race(rid)
		rows=sql("""SELECT d.name driver_name, t.name team_name, v.laps_completed,v.adjusted_time_ms,
                 IF(v.is_dsq,'dsq',v.status) status,
                 IF(r.status='finalized',rr.final_pos,v.provisional_pos) AS position,
                 IF(r.status='finalized',COALESCE(ps.points,0),v.provisional_points) AS points
                 FROM v_race_classification v JOIN race r USING(race_id)
                 JOIN race_result rr USING(race_id,driver_id,team_id) JOIN driver d USING(driver_id)
                 JOIN team t USING(team_id) LEFT JOIN points_scheme ps ON ps.position=rr.final_pos
                 WHERE v.race_id=%s ORDER BY position IS NULL,position""",rid)
		return show('race',race=race,rows=rows,
					fastest=sql("SELECT f.*,d.name driver_name FROM v_fastest_laps f JOIN driver d USING(driver_id) WHERE race_id=%s",rid),
					penalties=sql(decisions,rid) if race['status']=='finalized' else [])

	# Steward results
	@app.route('/steward/races/<int:rid>/results',methods=['GET','POST'])
	@require('steward')
	def results(rid):
		race=get_race(rid)
		if request.method=='POST':
			if request.form['action']=='complete':
				if race['status']!='scheduled':
					abort(409)
				sql("UPDATE race SET status='completed' WHERE race_id=%s",rid)
				flash('Race marked completed','success')
			else:
				fields=['team_id','status','grid_pos','laps_completed','total_time_ms','quali_time_ms','quali_pos']
				vals=[request.form.get(key) or None for key in fields]
				driver=request.form['driver_id']
				if first("SELECT 1 FROM race_result WHERE race_id=%s AND driver_id=%s",rid,driver):
					sql("UPDATE race_result SET "+','.join(key+'=%s' for key in fields)+" WHERE race_id=%s AND driver_id=%s",*vals,rid,driver)
				else:
					sql("INSERT INTO race_result(race_id,driver_id,"+','.join(fields)+") VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)",rid,driver,*vals)
				flash('Result saved','success')
			return redirect(request.path)
		return show('steward_results',race=race,drivers=sql("SELECT driver_id,name FROM driver"),
					rows=sql("SELECT rr.*,d.name driver_name,t.name team_name FROM race_result rr JOIN driver d USING(driver_id) JOIN team t USING(team_id) WHERE race_id=%s",rid))

	# Steward penalties
	@app.route('/steward/races/<int:rid>/penalties',methods=['GET','POST'])
	@require('steward')
	def penalties(rid):
		race=get_race(rid)
		if request.method=='POST':
			f=request.form
			if f['action']=='finalize':
				sql("CALL sp_finalize_race(%s)",rid)
				flash('Race finalized','success')
			else:
				sql("CALL sp_record_penalty(%s,%s,%s,%s,%s,%s,%s,@p,@b)",rid,f['driver_id'],g.user['user_id'],f['description'],f['time_penalty_s'],f['penalty_points'],int('is_dsq' in f))
				ban=first("SELECT banned_race_id FROM driver_ban WHERE ban_id=@b")
				flash('Penalty recorded'+(' · Banned from race '+str(ban['banned_race_id']) if ban else ''),'success')
			return redirect(request.path)
		return show('steward_penalty',race=race,penalties=sql(decisions,rid),
					drivers=sql("SELECT d.driver_id,d.name FROM driver d JOIN race_result rr USING(driver_id) WHERE race_id=%s",rid))

	# Cost cap
	@app.get('/steward/cost-cap')
	@require('steward')
	def costcap():
		return show('steward_costcap',rows=sql("SELECT * FROM v_cost_cap_status WHERE season_id=1 ORDER BY team_id"))

	# Team dashboard
	@app.get('/manager')
	@require('manager')
	def manager():
		team=g.user['team_id']
		return show('manager',cap=first("SELECT * FROM v_cost_cap_status WHERE team_id=%s AND season_id=1",team),
					expenses=sql("SELECT * FROM expense WHERE team_id=%s AND season_id=1",team),
					contracts=sql("SELECT c.*,d.name driver_name FROM contract c JOIN driver d USING(driver_id) WHERE team_id=%s",team),
					laps=sql("SELECT l.*,d.name driver_name FROM lap l JOIN race_result rr USING(race_id,driver_id) JOIN driver d USING(driver_id) WHERE rr.team_id=%s",team))

	# Audit log
	@app.route('/admin/audit',methods=['GET','POST'])
	@require('admin')
	def audit():
		if request.method=='POST':
			from flask import url_for
			return redirect(url_for('audit',table_name=request.form['table_name'],action=request.form['action']))
		table,action=request.args.get('table_name',''),request.args.get('action','')
		return show('admin_audit',rows=sql("SELECT * FROM audit_log WHERE (%s='' OR table_name=%s) AND (%s='' OR action=%s) ORDER BY log_id DESC",table,table,action,action))

	# Admin entities
	entities={
		'drivers':('driver','driver_id','name nationality date_of_birth license_no'),
		'teams':('team','team_id','name base_country founded_year'),
		'seasons':('season','season_id','year start_date end_date cost_cap_amount'),
		'tracks':('track','track_id','name country length_km laps'),
		'contracts':('contract','contract_id','driver_id team_id role salary start_date end_date'),
		'expenses':('expense','expense_id','team_id season_id category amount expense_date description'),
		'races':('race','race_id','season_id track_id round_no race_date'),
		'users':('app_user','user_id','username role team_id')
	}

	# Record management
	@app.get('/admin/<entity>')
	@app.route('/admin/<entity>/new',methods=['GET','POST'])
	@app.route('/admin/<entity>/<int:pk>/<operation>',methods=['GET','POST'])
	@require('admin')
	def records(entity,pk=None,operation=None):
		if entity not in entities or operation not in (None,'edit','delete'):
			abort(404)
		table,key,names=entities[entity]
		fields=names.split()
		columns=[(f,f.replace('_',' ').title()) for f in fields]
		base='/admin/'+entity
		select=f"SELECT {key} AS id,{','.join(fields)} FROM {table}"
		if request.path==base:
			return show('admin_list',title=entity.title(),columns=columns,rows=sql(select),fields=[])
		row=(first(select+f" WHERE {key}=%s",pk) or abort(404)) if pk else {}
		if operation=='delete' and request.method!='POST':
			abort(405)
		if request.method=='POST':
			values=[request.form.get(f) or None for f in fields]
			if operation=='delete':
				sql(f"DELETE FROM {table} WHERE {key}=%s",pk)
			elif table=='race' and not pk:
				sql("CALL sp_schedule_race(%s,%s,%s,%s,@r)",*values)
			else:
				if table=='app_user' and (not pk or request.form.get('password')):
					if not request.form.get('password') or len(request.form['password'].encode()) > 72:
						flash('Use a password between 1 and 72 bytes.', 'error')
						return redirect(request.path)
					fields.append('password_hash')
					values.append(bcrypt.hashpw(request.form['password'].encode(),bcrypt.gensalt()).decode())
				if pk:
					sql(f"UPDATE {table} SET "+','.join(f+'=%s' for f in fields)+f" WHERE {key}=%s",*values,pk)
				else:
					sql(f"INSERT INTO {table} ("+','.join(fields)+") VALUES ("+','.join(['%s']*len(fields))+")",*values)
			flash('Record deleted' if operation=='delete' else 'Record saved','success')
			return redirect(base)
		inputs=[]
		for f,label in columns:
			choices=[]
			if f=='role':
				choices=['race','reserve'] if table=='contract' else ['public','steward','manager','admin']
			if f=='category':
				choices=['staff','aerodynamics','power_unit','logistics','marketing','driver_salary']
			kind='date' if f.endswith('_date') or f=='date_of_birth' else 'text'
			if f.endswith('_id') or f in ('year','founded_year','length_km','laps','round_no','amount','salary','cost_cap_amount'):
				kind='number'
			optional=f in ('salary','description','founded_year') or (f=='end_date' and table=='contract') or (f=='team_id' and table=='app_user')
			inputs.append(dict(name=f,label=label,type=kind,step='any' if kind=='number' else None,
								required=not optional,value=row.get(f),options=[(k,k) for k in choices]))
		if table=='app_user':
			inputs.append(dict(name='password',label='New password',type='password',required=not pk))
		return show('admin_form',title=('Edit ' if pk else 'Add ')+entity[:-1],fields=inputs,rows=[],columns=columns)

	return app


# Entry point
if __name__=='__main__':
	with database() as connect:
		code=secrets.token_urlsafe(10)
		demo(connect,code)
		print('Temporary demo users: stew, manager, blue, admin. Session password:',code)
		make_app(connect).run(host='127.0.0.1',port=5051,use_reloader=False)
