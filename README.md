# Racing League Management System - RLMS

COMP3030 Databases and Database Systems - Final Group Project - Group: maxVinStappen

## Run the system

Needs Docker with Compose. Commands run in the repository folder.

1. Copy `.env.example` to `.env` and give every line a value. The command in that file fills it with random values.
2. `docker compose up --build`
3. In a second terminal, create the first administrator: `docker compose exec web flask create-user yourname admin`
4. Open <http://localhost:5000/login>

To rebuild the database from the scripts, run `docker compose down -v` (this deletes all data in it) and start again.

---

## 1. Brief Description

Our Racing League Management System (RLMS) is a database-driven web application for managing and inspecting the data of a racing championship inspired by Formula 1. It records seasons, tracks, races, teams, drivers, driver contracts, qualifying and race results, laps and pit stops, penalties and team expenses. League rules are enforced inside the database with constraints, views, stored procedures and triggers, and different user roles get different access to the data.

> All data used in the database and the system are generated and do not represent any real teams or drivers. This is a generic system developed from our own requirements and does not reflect any real internal system.

### Motivation

Racing leagues depend on rules that depend on each other: a post-race penalty changes finishing positions, positions change championship points, repeated infringements lead to race bans, and team spending is limited by a cost cap. The domain is a good fit for database coursework because these rules are truly relational: temporal constraints (contracts must not overlap), derived data that must stay consistent (classification after penalties), finality (results that must stop changing) and role-restricted data (finances visible only to the owning team). We want to show that a database-first design can enforce these rules itself, and provide a reproducible, inspectable system for studying them.

### Problems it solves

- **Problem 1 - Race results change after penalties are recorded.** Drivers' finishing times and positions can be affected by post-race penalties and disqualification by stewards ([Formula 1](https://www.formula1.com/en/latest/article/the-beginners-guide-to-f1-penalties.5lne3FfE8IXpGOagsmfq90)). Positions must always reflect the latest decisions, and final results must stop changing.

  **Solution:** raw race times and penalties are stored in tables, and the view `v_race_classification` uses window functions to calculate provisional positions and points, so every new penalty is reflected immediately. When stewards finalize a race, the stored procedure `sp_finalize_race` writes the final positions into `race_result` in one transaction and sets `race.status = 'finalized'`. Triggers then reject any change to that race's results and penalties.

  **Assumption:** after finalization nothing can be changed. In real life, appeals can change results even after they are finalized. We do not model appeals.

- **Problem 2 - No automated check for overlapping driver contracts.** A driver cannot have more than one team contract at a time, and a SQL `CHECK` constraint cannot enforce this because it only sees one row.

  **Solution:** `BEFORE INSERT` and `BEFORE UPDATE` triggers on `contract` compare the new date range (open-ended contracts allowed) with the driver's existing contracts, and also reject a third race driver for a team in the same period.

- **Problem 3 - Penalty points, race bans and expiry must be updated automatically.** A driver who reaches 12 penalty points within 12 months is banned from the next race, and the points are removed after the ban ([Formula 1](https://www.formula1.com/en/latest/article/the-beginners-guide-to-f1-penalties.5lne3FfE8IXpGOagsmfq90)). Penalty points also expire after 12 months.

  **Solution:** MySQL triggers cannot modify the table that fired them, so penalties go through the stored procedure `sp_record_penalty`, which runs in one transaction. It inserts the penalty, sums the driver's active points (last 12 months, issued after their last served ban), and creates a `driver_ban` row for the next race when the total reaches 12. Penalty rows are never deleted: when the banned race is finalized, the ban is marked as served (`served_on`), and only penalties issued after that date count. A trigger on `race_result` rejects a banned driver in the banned race.

  **Assumption:** after a race ban, all penalty points are cleared. In the real rules, only 12 points are deducted.

- **Problem 4 - Sensitive data and changes are not controlled.** Contracts, finance records and penalty decisions must be visible only to specific roles, passwords must be protected, and every change to sensitive data must be traceable to a user.

  **Solution:** MySQL roles with `GRANT` on views and stored procedures only, row-level filtering for team managers, passwords hashed with bcrypt in Python, prepared statements everywhere, and an immutable `audit_log` filled by triggers. Because a trigger only sees the shared MySQL account (`CURRENT_USER()`), Flask sets the session variable `@app_user_id` on the connection before each write and resets it afterwards. Critical procedures also record the acting user directly (for example `penalty.issued_by`).

- **Problem 5 - Finance is disconnected from the racing rules.** Expenses are stored, but they do not influence the competition.

  **Solution:** a season **cost cap**. The view `v_cost_cap_status` totals each team's cap-eligible spending per season (marketing and driver salaries excluded) and compares it with `season.cost_cap_amount`. Teams over the cap are flagged as a *minor* (up to 5 % over) or *material* (more than 5 % over) breach, and the matching constructors' points deduction is applied in the constructor standings view ([FIA Cost Cap Administration](https://www.fia.com/node/43973)). Cap amounts and deductions are fictional values inspired by the FIA categories.

**Goal:** design and implement a relational database and web interface that keeps these records consistent, automates the dependent calculations, and restricts each role to the data it needs.

---

## 2. Functional & Non-functional Requirements

### Functional requirements

| ID | Requirement | Main MySQL feature |
|----|-------------|--------------------|
| FR1 | Manage entities (add, edit, delete, search, filter, sort) for seasons, tracks, races, teams, drivers, contracts, expenses and users, using parameterised SQL. | Constraints, indexes |
| FR2 | Record qualifying and race results for each driver. Provisional positions and points are calculated automatically from race times, time penalties, disqualifications and the points scheme. Driver and constructor standings are calculated from finalized results. | Views, window functions |
| FR3 | Admin schedules races for a season. Two races on the same date, the same track twice, or a duplicate round number in one season are rejected with a readable message. | `UNIQUE` constraints, validation procedure |
| FR4 | Admin records driver contracts. Overlapping contracts for one driver, and more than two race drivers for one team at the same time, are rejected. Open-ended contracts are allowed. | Triggers, `CHECK` constraints |
| FR5 | Stewards record penalties (time penalty, penalty points, disqualification). A driver reaching 12 active penalty points within 12 months is banned from the next race, and their points are cleared once the ban is served. Banned drivers cannot be entered in the banned race. | Stored procedure, transaction, triggers, view |
| FR6 | Stewards finalize a race. Final positions are saved (points are derived from them and the points scheme), the race's bans are marked as served, and the race's results and penalties are locked against further changes. | Stored procedure, transaction, lock triggers |
| FR7 | Season cost cap: teams exceeding the cap are flagged (minor / material) and a constructors' points deduction is applied in the standings. | Views, `GROUP BY`, `CASE` |
| FR8 | Reports: daily, monthly and annual team expenses; driver and constructor standings; fastest laps per race; average pit-stop time per team; teammate comparison. | `GROUP BY`, window functions, views |
| FR9 | User authentication with role-based access control. Every change to results, penalties, contracts, expenses and users is written to an immutable audit log together with the application user. | Roles and `GRANT`, audit triggers, session variable |
| FR10 | Web dashboard with charts for standings, expenses against the cap, and performance statistics. | Views feeding the UI |

### Non-functional requirements

- **Access and security:** separate MySQL accounts per role with `GRANT` on views and procedures; passwords are **hashed with bcrypt in Python** (hashing is one-way and is not encryption), so plaintext passwords never reach MySQL or its query logs; prepared statements everywhere to prevent SQL injection; secrets in a `.env` file that is never committed.
- **Data integrity:** schema normalized to 3NF, with one deliberate exception (`driver_ban.status` can be derived from `served_on`, and a `CHECK` constraint keeps the two consistent); `race_result.final_pos` is a stored calculated value that does not break 3NF, and `audit_log` stores each changed row as one JSON value that is never searched by its contents; primary and foreign keys on every table (`ON DELETE RESTRICT`); `NOT NULL`, `CHECK` and `UNIQUE` constraints; transactions for multi-step updates.
- **Performance:** composite indexes on the measured slow queries; `EXPLAIN` / `EXPLAIN ANALYZE` plans and timings recorded before and after optimization on generated data of at least several hundred thousand `lap` rows. Partitioning is evaluated on a copy of the `lap` table, because MySQL cannot partition InnoDB tables that have foreign keys; the trade-off is documented.
- **Auditability:** fixed and immutable audit log of changes to sensitive tables; the log cannot be updated or deleted by any application account.
- **Usability:** responsive web interface with filtering, sorting and clear error messages (database rule messages are shown to the user).
- **Reproducibility:** schema, sample data, tests and seed scripts are in the repository, and the whole system starts with `docker compose up` on a clean machine.

### User roles and access

Access is enforced by MySQL accounts with `GRANT` on views and procedures, plus an application-level role stored in `app_user`. MySQL has no built-in row-level security, so "own team only" access is enforced by server-side queries that use the `team_id` from the user's login session (for example, the manager of Team A cannot see the expenses or contracts of Team B).

| Data | Public user | Steward | Team manager | Admin |
|------|:-----------:|:-------:|:------------:|:-----:|
| Results, standings, calendar | Yes | Yes | Yes | Yes |
| Public performance statistics | Yes | Yes | Yes | Yes |
| Detailed performance (laps, pit stops) | - | All teams | Own team | Yes |
| Penalties and bans | Final penalties only | Create until the race is finalized | View own team | Yes |
| Contracts and expenses | - | - | Own team | Yes |
| Cost-cap status | - | All teams (read) | Own team | Yes |
| Users, roles, audit log | - | - | - | Yes |

---

## 3. Planned Core Entities

Preliminary outline (14 entities); to be finalized in the design document (ERD, DDL, indexes).

| Entity | Key attributes (preliminary) | Expected relationships |
|--------|------------------------------|------------------------|
| Season | season_id, year, start_date, end_date, cost_cap_amount | 1-N Race, 1-N Expense |
| Track | track_id, name, country, length_km, laps | 1-N Race |
| Race | race_id, season_id, track_id, round_no, race_date, status (scheduled / completed / finalized) | N-1 Season, Track; 1-N Race Result, Lap, Penalty |
| Points Scheme | position, points | Lookup used by the classification view |
| Team | team_id, name, base_country, founded_year | N-M Driver via Contract; 1-N Expense |
| Driver | driver_id, name, nationality, date_of_birth, license_no | N-M Team via Contract; N-M Race via Race Result |
| Contract | contract_id, driver_id, team_id, role (race / reserve), salary, start_date, end_date | Associative entity Driver-Team |
| Race Result | race_id, driver_id, team_id, quali_time_ms, quali_pos, grid_pos, laps_completed, total_time_ms, status (finished / dnf / dns), final_pos | Associative entity Driver-Race; `final_pos` filled by `sp_finalize_race`; points derived from `final_pos` and Points Scheme |
| Lap | race_id, driver_id, lap_no, lap_time_ms, pit_duration_ms | N-1 Race, Driver (weak entity) |
| Penalty | penalty_id, race_id, driver_id, issued_by, description, time_penalty_s, penalty_points, is_dsq, issued_at | N-1 Race, Driver, App User |
| Driver Ban | ban_id, penalty_id (unique), banned_race_id, status (scheduled / served), served_on | N-1 Penalty, Race (driver reached through Penalty) |
| Expense | expense_id, team_id, season_id, category, amount, expense_date, description | N-1 Team, Season |
| App User | user_id, username, password_hash, role, team_id, created_at | Optional N-1 Team |
| Audit Log | log_id, app_user_id, db_account, table_name, action, row_pk, old_values, new_values, changed_at | Optional N-1 App User; written by triggers |

![ER diagram of the RLMS database](figures/ER%20Final%20Project%20Database.svg)

**Main views and procedures:** `v_race_classification`, `v_driver_standings`, `v_constructor_standings`, `v_cost_cap_status`, `v_driver_active_points`, `sp_record_penalty`, `sp_finalize_race`.

---

## 4. Tech Stack

| Layer | Choice | Notes |
|-------|--------|-------|
| Database | MySQL 8.4 LTS (InnoDB) | MySQL Workbench for the ERD and queries; scripts in the repository are the source of truth |
| Back end | Python 3.12, Flask 3.x | Parameterised queries through the MySQL connector, bcrypt for passwords, CSRF protection |
| Front end | HTML, CSS, JavaScript, Bootstrap 5.3, Chart.js 4.x | Dashboards and CRUD pages; libraries stored locally so the demo works offline |
| Deployment | Docker Compose (MySQL + Flask/gunicorn) | One-command start from a clean machine |
| Version control | GitHub (public repository) | Branch per deliverable, pull-request review |
| Testing | SQL test scripts, pytest, manual test matrix | Constraint, trigger and role-permission tests |

---

## 5. Team Members and Roles

Tam and Khanh design the schema and views. Duc and Nhan build the procedures, triggers and web application on that design. Khanh and Tam also prepare the data, tune the queries, test the system, write the report and slides, and give the live demo.

| Member | Primary role | Sections owned |
|--------|--------------|----------------|
| Le Huy Tam | Database design, testing and slides | ERD, DDL and normalization to 3NF; test plan and execution, slides, live demo and half of the report |
| Nguyen Hong Khanh | Data, performance and report | Views and reports, seed data and large synthetic dataset, query tuning and load testing, live demo and half of the report |
| Nguyen Trong Nhan | Back end and security | Proposal and requirements, Flask back end, authentication, MySQL roles and grants and Docker deployment |
| Nguyen The Minh Duc | Procedures, triggers and front end | Procedures and triggers for contracts, penalties, bans, finalization, locking, calendar, cost cap and audit log; web interface and dashboards |

Duc and Nhan hand over notes and code excerpts for the report, and everyone supports the others when needed.

---

## 6. Project Timeline

| Date (2026 unless noted) | Milestone | Planned activities |
|-------------|-----------|--------------------|
| Dec 13 | Team registration and topic selection | Propose ideas, create the GitHub repository, add collaborators, submit README and link |
| Dec 14-21 | Requirements and peer review | Finalize requirements, review other teams' proposals, resolve the feedback issue, publish proposal v2 |
| Dec 21-22 | Design | Simplify the schema (v3), ERD, 3NF normalization, DDL scripts, indexes, Flask skeleton |
| Dec 22-24 | Implementation | Seed data, views, procedures, triggers, audit log, roles and grants, web pages |
| Dec 24-25 | Testing and tuning | Constraint and role tests, large generated dataset, `EXPLAIN` before/after, dashboards, bug fixes; code freeze Dec 25 |
| Dec 26 | Report and slides | Report (PDF) and slides (PDF) complete, demo script, first rehearsal |
| Dec 27 | Final submission | Last rehearsals, submission of report, slides and documented code on GitHub (tag `v1.0`) |
| Jan 11-15, 2027 (date not fixed) | Final presentation | 10-15 minute demo: CRUD, reports, admin functions; Q&A |

---

## References

- ESPN. "How do F1 penalties work?" espn.com/racing/story/_/id/45508089
- Formula 1. "The beginner's guide to F1 penalties." formula1.com/en/latest/article/the-beginners-guide-to-f1-penalties.5lne3FfE8IXpGOagsmfq90
- FIA. Cost Cap Administration. fia.com/node/43973
- Motorsport Magazine. "What is Formula 1's cost cap?" motorsportmagazine.com
- Racing League Tools (overtake.gg/downloads/racing-league-tools.71004); Racey (g2.com/sellers/racey)