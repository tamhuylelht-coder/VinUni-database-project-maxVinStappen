# app/

Flask application. Python 3.12, Flask 3, Gunicorn, port 5000. To start it, see the README in the repository root.

| Path | Content |
|---|---|
| `__init__.py` | `create_app()`: configuration, CSRF, database error messages |
| `db/` | Connections and prepared statements. Each role uses its own MySQL account |
| `auth/` | Login, 30 minute session, `require_role`, `flask create-user` |
| `routes/common.py` | Shared queries, race times, messages for rejected changes |
| `routes/public.py` | Calendar, race page |
| `routes/dashboards.py` | Standings, cost cap |
| `routes/steward.py` | Race control, entry list, results, penalties, finalization |
| `routes/manager.py` | Team overview |
| `routes/admin.py` | Overview, record pages, search, forms, audit log |

## Features

Stewards and administrators work with races, drivers and teams instead of database tables. The pain points behind each feature are in [PRODUCT.md](../docs/PRODUCT.md).

**Steward**

- **Race control** (`/steward`): unfinished rounds with their next action, penalty points, coming bans and cost-cap breaches.
- **Race workspace:** results, penalties and review are three steps of one race, each with its progress.
- **Entry list:** the drivers under contract on race day, with their team. Saving a result opens the next driver. Banned drivers are marked.
- **Ban warning:** the penalty form says when the points lead to a ban and asks for confirmation.
- **Review before locking:** missing results, penalties and the provisional order are next to the Finalize button.

**Administrator**

- **Overview** (`/admin`): incomplete line-ups, drivers without a contract, contracts that end within 90 days, cap breaches, a missing season and the latest changes.
- **Record pages** for drivers, teams, seasons, tracks and races, with everything connected to them.
- **Add in context:** a form opened from a record is already filled in and returns to that record.
- **Search** by name, license number, year or username. A single match opens directly.
- **Safe delete:** the page names the records that still use an entry.
- **Readable audit log:** user, record, and the old and new value of each changed field.

**All forms**

- A rejected form keeps its values and shows the reason.
- Race times are written as `1:12:58.489`. Milliseconds are still accepted.

Permission check of the MySQL accounts: `docker compose -f docker/docker-compose.yml exec web python tests/nhan/check_roles.py`
