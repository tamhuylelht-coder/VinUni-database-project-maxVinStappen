# app/

Flask application. Python 3.12, Flask 3, Gunicorn, port 5000. To start it, see the README in the repository root.

| Path | Content |
|---|---|
| `__init__.py` | `create_app()`: configuration, CSRF, database error messages |
| `db/` | Connections and prepared statements. Each role uses its own MySQL account |
| `auth/` | Login, 30 minute session, `require_role`, `flask create-user` |
| `routes/public.py` | Calendar, race page |
| `routes/dashboards.py` | Standings, cost cap |
| `routes/steward.py` | Results, penalties, finalization |
| `routes/manager.py` | Team overview |
| `routes/admin.py` | Records, audit log |

Permission check of the MySQL accounts: `docker compose exec web python tests/nhan/check_roles.py`
