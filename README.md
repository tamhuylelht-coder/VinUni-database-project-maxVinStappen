# Racing League Management System (RLMS)

RLMS is a web application that manages a racing championship inspired by Formula 1. The league rules are enforced inside the MySQL database, so they hold for every change, not only for changes made through the website.

COMP3030 Databases and Database Systems, Final Group Project, VinUniversity. Group maxVinStappen.

![Championship standings page](docs/evidence/duc/standings-desktop.png)

[Mobile view](docs/evidence/duc/standings-mobile.png) · [Role workflows and pain points](docs/PRODUCT.md) · [Interface design](docs/DESIGN.md)

> All data is generated. It does not describe any real team or driver.

## Table of Contents

1. [About](#about)
2. [Features](#features)
3. [Tech Stack](#tech-stack)
4. [Architecture](#architecture)
5. [Project Structure](#project-structure)
6. [Getting Started](#getting-started)
7. [Configuration](#configuration)
8. [Security](#security)
9. [Contribution Guidelines](#contribution-guidelines)
10. [What's Next](#whats-next)
11. [License](#license)
12. [Acknowledgements](#acknowledgements)
13. [Authors](#authors)

## About

A racing league depends on rules that affect each other. A penalty changes the finishing order, the order changes championship points, repeated penalties lead to race bans, and team spending is limited by a cost cap. Applied by hand, one correction requires changes in several places, and it is hard to see who made them.

RLMS keeps these records consistent. The project has three objectives:

- Enforce the league rules in the database itself.
- Show each user only the data that the role of the user needs.
- Provide a system that anyone can rebuild and inspect on one computer.

## Features

- **Calendar and results:** season calendar, race results, fastest laps and championship standings, open to everyone.
- **Penalties and bans:** time penalties, penalty points and disqualifications. A driver who reaches 12 points within 12 months is banned from the next race.
- **Race finalization:** final positions are saved, and the results and penalties of the race are locked.
- **Contracts:** overlapping contracts and a third race driver in one team are rejected.
- **Cost cap:** team spending is compared with the season cap, and a breach costs constructor points.
- **Team overview:** a manager sees the laps, contracts and expenses of their own team.
- **Race workspace:** a steward sees which round needs work and follows three steps: results, penalties, review. The page warns before a penalty causes a ban.
- **Record pages:** an administrator opens a driver, team, season, track or race and sees everything connected to it. An overview lists what needs attention.
- **Forms that help:** a rejected form keeps its values and shows the reason.
- **Audit log:** changes to results, penalties, contracts, expenses and users are recorded with the old and new values and cannot be edited.

## Tech Stack

| Layer | Tools |
|---|---|
| Database | MySQL 8.4 (InnoDB) |
| Back end | Python 3.12, Flask 3, Gunicorn, MySQL Connector, bcrypt, Flask-WTF |
| Front end | Jinja templates, Bootstrap 5.3, Chart.js 4, all stored locally |
| Deployment | Docker Compose |
| Documents | Markdown, built to PDF with `tools/md2pdf.py` |

## Architecture

![Architecture of RLMS](docs/report/figures/architecture.svg)

The browser talks to a Flask application, which runs in one container. MySQL runs in a second container. There are no external services.

- **One account per role.** The application connects to MySQL with the account that matches the role of the signed-in user.
- **Rules in the database.** Views calculate classifications, standings and cost-cap status. Stored procedures schedule races, record penalties and finalize races. Triggers reject changes that break a rule.
- **Data model.** The schema has 14 tables in third normal form.

![Entity-relationship diagram](docs/report/figures/erd.svg)

The full design is described in the [report source](docs/markdown/final-report.md).

## Project Structure

```text
app/                 Flask application
  auth/              login, sessions, role checks
  db/                database connections
  routes/            pages for each role
  static/, templates/
db/                  SQL scripts, run in number order (01 to 08)
  demo/              demo reset and demo steps
  perf/              large dataset and query tuning
  tests/             tests of the league rules
  generate_seed.py   writes the demo data, 06_seed.sql
tests/               website and permission checks, one folder per member
docker/              starts the whole system
  docker-compose.yml database and website services
  Dockerfile         website image
  .env.example       settings to copy into docker/.env
docs/
  PRODUCT.md         roles, pain points and features
  DESIGN.md          interface design
  markdown/          report sources
  report/            final report PDF and figures
  design-document/   submitted design document
  slides/            slide outline
  evidence/          screenshots and test output
  test_results.md    commands and latest results
backups/             local database dumps, not in Git
tools/               PDF builder
requirements.txt     packages of the website
```

## Getting Started

**You need:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) or Docker with Compose, Git, and Python 3 for the setup commands.

1. **Get the code.**
   ```bash
   git clone https://github.com/tamhuylelht-coder/VinUni-database-project-maxVinStappen.git
   cd VinUni-database-project-maxVinStappen
   ```
2. **Create the settings file** with random passwords.
   ```bash
   python -c "import re,secrets;t=open('docker/.env.example').read();open('docker/.env','x').write(re.sub(r'(?m)=$',lambda m:'='+secrets.token_hex(24),t))"
   ```
3. **Set the password of the demo accounts** (optional). The accounts in the repository use a password that is not published. To choose your own, run this before the first start.

   PowerShell:
   ```powershell
   pip install bcrypt==5.1.0
   $env:DEMO_PASSWORD = "your-demo-password"
   python db/generate_seed.py
   ```
   Bash:
   ```bash
   pip install bcrypt==5.1.0
   DEMO_PASSWORD="your-demo-password" python db/generate_seed.py
   ```
4. **Start the system.**
   ```bash
   docker compose -f docker/docker-compose.yml up --build
   ```
5. **Sign in** at <http://localhost:5000/login>.

| Account from the demo data | Role |
|---|---|
| `admin` | Admin |
| `steward` | Steward |
| `manager_cobalt`, `manager_ember` | Team manager |
| `public` | Public |

If you skipped step 3, create your own administrator in a second terminal. Use a name other than `admin`.

```bash
docker compose -f docker/docker-compose.yml exec web flask create-user yourname admin
```

**Start again from an empty database.** This deletes all data in it.

```bash
docker compose -f docker/docker-compose.yml down -v
docker compose -f docker/docker-compose.yml up --build
```

**Restore the demo data** without rebuilding: see [db/demo/](db/demo/README.md).

## Configuration

All settings are read from `docker/.env`. Docker Compose stops with a message if a required value is missing.

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | signs the session cookies |
| `MYSQL_ROOT_PASSWORD` | MySQL root account, used to create the database |
| `RLMS_AUTH_PASSWORD` | account used for login |
| `RLMS_PUBLIC_PASSWORD`, `RLMS_STEWARD_PASSWORD`, `RLMS_MANAGER_PASSWORD`, `RLMS_ADMIN_PASSWORD` | one account for each role |
| `WEB_PORT` | port of the website, 5000 by default |

Account passwords need at least 12 letters, digits, `-` or `_`. MySQL reads the settings only when it creates the database, so after a password change run `docker compose -f docker/docker-compose.yml down -v` first.

The database port is not published to the computer, and no external API is used.

## Security

**Protections in place**

- Passwords are stored as salted bcrypt hashes.
- Sessions are signed and end after 30 minutes without activity. Every form has a CSRF token.
- Pages check the role, and each role has its own MySQL account with limited rights.
- Values reach MySQL only through prepared statements.
- No application account can change or delete the audit log.

**Rules for contributors**

- Never commit `docker/.env`, passwords or keys.
- Send values to MySQL as parameters. Never build SQL from user input.
- Give a new page a role check, and give its MySQL account only the rights it needs.
- Keep the CSRF token in every form, and do not use `|safe` on data from the database.

**Known limits:** the website uses HTTP and is meant for one computer. Team managers are separated by the application, because MySQL has no row-level security. The steward account could set a race to finalized without the procedure, although the website never does.

## Contribution Guidelines

To check layout and chart rendering against a running demo, install Chrome and the Python dependencies in `tests/duc/requirements.txt`. Run `python tests/duc/check_responsive.py`. It checks public pages at six widths. Set `DEMO_PASSWORD` to the shared demo password to include the private pages. Set `RLMS_URL` when using a port other than 5000. The check does not edit records.

1. Create a branch named `yourname/task`.
2. Make your change. Indent with tabs, and start a block of code with a short comment.
3. Run the checks that cover your change. The commands and latest results are in [docs/test_results.md](docs/test_results.md). Some of them reset the demo data.
4. Open a pull request. Another member reviews it before it is merged into `main`.

Report a problem through [GitHub Issues](https://github.com/tamhuylelht-coder/VinUni-database-project-maxVinStappen/issues).

## What's Next

- Finalize races only through the stored procedure.
- Serve the website over HTTPS with secure cookies.
- Record changes to more tables in the audit log.
- Support appeals that reopen a finalized race.

## License

The code is released under the [MIT License](LICENSE). Bootstrap, Chart.js, Exo 2 and Inter keep their own licenses in [app/static/vendor/](app/static/vendor/). The fonts used by the PDF builder are covered by the [GUST Font License](tools/fonts/NOTICE.md).

The car illustration is an original drawing of a generic open-wheel car. It shows no real team, brand or sponsor.

## Acknowledgements

- Dr. Le Duy Dung, course supervisor.
- Nguyen Xuan Tung and Nguyen Thi Ha Lan, teaching assistants.
- MySQL, Flask, Bootstrap, Chart.js and bcrypt.
- League rules were inspired by [Formula 1 penalty points](https://www.formula1.com/en/latest/article/the-beginners-guide-to-f1-penalties.5lne3FfE8IXpGOagsmfq90) and the [FIA cost cap](https://www.fia.com/node/43973).

## Authors

| Member | Main work |
|---|---|
| Le Huy Tam | database design, testing and slides |
| Nguyen Hong Khanh | data, performance and report |
| Nguyen Trong Nhan | back end, security and deployment |
| Nguyen The Minh Duc | procedures, triggers and web pages |

For questions or collaboration, open a [GitHub issue](https://github.com/tamhuylelht-coder/VinUni-database-project-maxVinStappen/issues).
