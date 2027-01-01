# Preview dependencies
import secrets
import sys
import bcrypt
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


# The real application, on the temporary database
def make_app():
	sys.path.insert(0, str(ROOT))
	from app import create_app
	return create_app()


# Entry point
if __name__=='__main__':
	with database() as connect:
		code=secrets.token_urlsafe(10)
		demo(connect,code)
		print('Temporary demo users: stew, manager, blue, admin. Session password:',code)
		make_app().run(host='127.0.0.1',port=5051,use_reloader=False)
