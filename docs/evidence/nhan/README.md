# Handover notes: back end, login, MySQL accounts, Docker

From Nhan to Khanh and Tam. A first version of all seven sections is already in `docs/markdown/final-report.md`. Please edit it instead of starting again. Screenshots are in this folder.

## 5.1 Authentication (Khanh)

- The username is looked up with a prepared statement and the password is checked with bcrypt.
- An unknown user and a wrong password give the same message and take about the same time.
- The session cookie is signed and holds the user ID, not the role or team.
- A session ends after 30 minutes without activity. The cookie is `HttpOnly` and `SameSite=Lax`.
- Every form has a CSRF token. A request without one gets error 400.

Code: `login()` in `app/auth/__init__.py`. Screenshot: `01-login-failed.png`.

```python
stored = user['password_hash'].encode() if user else UNKNOWN_USER
if len(password) <= MAX_PASSWORD and bcrypt.checkpw(password, stored) and user:
```

## 5.2 Password protection (Khanh)

- Hashes are created in Python, so MySQL never receives a plain password.
- Each hash has its own salt. The cost factor is 12.
- New passwords need 8 to 72 bytes, because bcrypt reads at most 72.
- Only `rlms_auth` and `rlms_admin` can read the hashes.
- The audit log leaves the hash out.

Code: `hash_password()` in `app/auth/__init__.py`. Screenshot: `02-password-length.png`.

```python
return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
```

## 5.4 Database-level security (Khanh)

- There are five accounts: one for each role and `rlms_auth` for login.
- Stewards add penalties and finalize races only through procedures.
- The new view `v_final_penalties` hides penalties until the race is finalized. The view `v_race_entries` shows stewards the drivers under contract without their salaries. The database now has 13 views.
- Test: 29 of 29 checks passed (8 allowed, 21 refused). The screenshot shows the first run, with 26 checks.
- Known gap: the steward account can set `race.status` to `finalized` without the procedure. The website never does this.

Code: `db/08_roles.sh`. Screenshot: `04-accounts.png`.

```sql
GRANT EXECUTE ON PROCEDURE sp_record_penalty TO rlms_steward;
GRANT EXECUTE ON PROCEDURE sp_finalize_race  TO rlms_steward;
```

## 5.6 Environment and configuration (Khanh)

- All passwords and the secret key are in `docker/.env`, which Git ignores.
- `docker/.env.example` lists the names without values.
- Docker Compose stops with a message if a value is missing.
- The web container never receives the MySQL root password.
- The database port is not published, and the website is reachable only from the same computer.

Code: `docker/docker-compose.yml`. Output: `git check-ignore docker/.env` prints `docker/.env`.

```yaml
SECRET_KEY: ${SECRET_KEY:?copy docker/.env.example to docker/.env and fill it in}
```

## 6.1 Overview (Tam)

- Browser, Flask with Gunicorn, and MySQL 8.4. The last two run in Docker.
- Each request opens a connection with the MySQL account of the user's role.
- `@app_user_id` is set on that connection, so the audit log knows the user.
- Messages from triggers and procedures (SQLSTATE 45000) are shown to the user.
- Other database errors are logged, and the user sees a general message.

Code: `sql()` in `app/db/__init__.py`. Figure: `docs/report/figures/architecture.svg`.

```python
g.db = connect(g.user.get('role', 'public'))
run(g.db, 'SET @app_user_id = %s', g.user.get('user_id'))
```

## 6.2 User access (Tam)

- Standings, calendar and race pages need no login.
- After login, stewards see race control, managers their team and admins the overview.
- `require_role` protects every other page and returns error 403.
- The role is read again on each request, so a change takes effect immediately.
- A manager's team comes from the account, never from the address.

Code: `require_role()` in `app/auth/__init__.py`. Screenshots: `06-steward-home.png`, `07-steward-forbidden.png`.

```python
if g.user.get('role') not in roles:
	abort(403)
```

## 7.2 Deployment (Khanh)

- `docker compose -f docker/docker-compose.yml up --build` starts both services.
- MySQL runs `db/01` to `db/08` in order when its volume is empty.
- The website waits until the database answers a query from `rlms_public`.
- `flask create-user` creates the first administrator.
- Tested on Windows with Docker and MySQL 8.4.13.

Code: `docker/docker-compose.yml`. Screenshot: `08-docker-start.png`.

```yaml
depends_on:
  db:
    condition: service_healthy
```
