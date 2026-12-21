# Racing League Management System - RLMS

COMP3030 Databases and Database Systems - Final Group Project - Group: maxVinStappen

**Proposal v2** (revised after peer review on the project issue; see [Revision notes](#revision-notes-v2))

---

## 1. Brief Description

Our Racing League Management System (RLMS) is a database-driven web application for managing and inspecting the data of a racing championship inspired by Formula 1. It records seasons, tracks, teams, drivers, driver contracts, races, qualifying and race results, laps and pit stops, penalties, sponsors and expenses. League rules are enforced inside the database with constraints, views, stored procedures and triggers, and different user roles get different access to the data.

> All data used in the database and the system are generated and do not represent any real teams or drivers. This is a generic system developed from our own requirements and does not reflect any real internal system.

### Motivation

Racing leagues depend on rules that depend on each other: a post-race penalty changes finishing positions, positions change championship points, repeated infringements lead to race bans, and team spending is limited by a cost cap. Small leagues often manage this in spreadsheets or in closed tools, so rules are re-applied by hand, results are changed silently, and nobody can say who changed what. The domain is also a good fit for database coursework because the rules are truly relational: temporal constraints (contracts must not overlap), derived data that must stay consistent (classification after penalties), finality (results that must stop changing) and role-restricted data (finances visible only to the owning team). We want to show that a database-first design can enforce these rules itself, and provide a reproducible, inspectable system for studying them.

### Problems it solves

- **Problem 1 - Race results change after penalties are recorded.** Drivers' finishing times and positions can be affected by post-race penalties and disqualification by stewards ([Formula 1](https://www.formula1.com/en/latest/article/the-beginners-guide-to-f1-penalties.5lne3FfE8IXpGOagsmfq90)). Positions must always reflect the latest decisions, and final results must stop changing.

  **Solution:** race results and penalties are stored in tables; a view with window functions calculates positions and points, so every new penalty is reflected immediately. When stewards finalize a race, the stored procedure `sp_finalize_race` copies the view's output into the `final_result` table in one transaction and sets `race.status = 'finalized'`. Triggers then reject any change to the race's results, qualifying results, penalties and final results.

  **Assumption:** after finalization nothing can be changed. In real life appeals can change results even after they are finalized; we do not model appeals.

- **Problem 2 - No automated check for overlapping driver contracts.** A driver cannot have more than one team contract at a time, and a SQL `CHECK` constraint cannot enforce this because it only sees one row.

  **Solution:** a `BEFORE INSERT` / `BEFORE UPDATE` trigger on `contract` compares the new date range (open-ended contracts allowed) with the driver's existing contracts, and also rejects a third race driver for a team in a season.

- **Problem 3 - Penalty points, race bans and expiry must be updated automatically.** A driver who reaches 12 penalty points within 12 months is banned from the next race, and the points are removed after the ban ([FIA](https://www.fia.com/sites/default/files/2026_f1_penalty_guidelines.pdf)). Penalty points also expire after 12 months.

  **Solution:** MySQL triggers cannot modify the table that fired them, so penalties go through the stored procedure `sp_record_penalty`, which runs in one transaction: it inserts the penalty, sums the active points (last 12 months, after the driver's last reset), and creates a row in `driver_ban` for the next race when the total reaches 12. Penalty rows are never deleted: after the banned race, `sp_finalize_race` inserts a row in `penalty_point_reset`, and only penalties after that date count. A trigger on `race_result` rejects a banned driver in the banned race.

  **Assumption:** after a race ban all penalty points are cleared. In real rules only 12 points are deducted.

- **Problem 4 - Sensitive data and changes are not controlled.** Contracts, finance records and penalty decisions must be visible only to specific roles, passwords must be protected, and every change to sensitive data must be traceable to a user.

  **Solution:** MySQL roles and `GRANT` on views and stored procedures only, row-level filtering for team managers, passwords hashed with bcrypt in the application (Python), prepared statements everywhere, and an immutable `audit_log` filled by triggers. Because a trigger only sees the shared MySQL account (`CURRENT_USER()`), Flask sets the session variable `@app_user_id` on the connection before each write and resets it afterwards; critical operations also take `p_user_id` as a procedure parameter.

- **Problem 5 - Finance is disconnected from the racing rules.** Expenses and sponsorships are stored, but they do not influence the competition.

  **Solution:** a season **cost cap**. A view totals the cap-eligible spending of each team per season; a procedure and a trigger on `expense` flag teams that exceed the cap as a *minor* (up to 5 % over) or *material* (more than 5 % over) breach, and the breach applies a constructors' points deduction that flows into the constructor standings view ([FIA cost cap](https://www.fia.com/node/43973)). Cap amounts and deductions are fictional values inspired by the FIA categories.

**Goal:** design and implement a relational database and web interface that keeps these records consistent, automates the dependent calculations, and restricts each role to the data it needs.

---

## 2. Functional & Non-functional Requirements

### Functional requirements

| ID | Requirement | Main MySQL feature |
|----|-------------|--------------------|
| FR1 | Manage entities (add, edit, delete, search, filter, sort) for seasons, tracks, teams, drivers, staff, cars, races, sponsors and expenses using parameterised SQL. | Constraints, indexes |
| FR2 | Qualifying results, race results, final results, driver and constructor standings are updated automatically from the rules (penalties, disqualification, points scheme). | Views, window functions, stored procedure, trigger |
| FR3 | Admin schedules races for a season; two races on the same date, the same track twice, or a duplicate round in one season are rejected with a readable message. | Unique constraints, validation procedure |
| FR4 | Admin records driver contracts; overlapping contracts for one driver and more than two race drivers per team per season are rejected. | Trigger, check constraints |
| FR5 | Stewards record incidents and penalties; classification is recalculated; a driver reaching 12 penalty points within 12 months is banned from the next race; finalizing a race locks its results. | Transaction, stored procedure, view, lock triggers |
| FR6 | Monthly and annual reports on team expenses, driver standings, fastest laps, average pit-stop time per team and teammate performance. | GROUP BY, window functions, views |
| FR7 | Season cost cap: teams exceeding the cap are flagged (minor / material) and a constructors' points deduction is applied. | View, trigger, stored procedure |
| FR8 | User authentication with role-based access control; every change to results, penalties, contracts, expenses and users is written to an immutable audit log together with the application user. | Roles and GRANTs, audit triggers, session variable |
| FR9 | Web dashboard with charts for standings, revenue and expenses against the cap, and performance statistics. | Views feeding the UI |

### Non-functional requirements

- **Access and security:** separate MySQL accounts per role with `GRANT` on views and procedures; passwords are **hashed with bcrypt in Python** (hashing is one-way and is not encryption) so plaintext passwords never reach MySQL or its query logs; prepared statements everywhere to prevent SQL injection; secrets in a `.env` file that is never committed.
- **Data integrity:** normalized schema to 3NF, primary and foreign keys on every table (`ON DELETE RESTRICT`), `NOT NULL`, `CHECK` and `UNIQUE` constraints, transactions for multi-step updates.
- **Performance:** composite indexes on the proven queries; `EXPLAIN` / `EXPLAIN ANALYZE` plans and timings recorded before and after optimisation on generated data of at least several hundred thousand rows (laps, pit stops). Partitioning is evaluated on a copy of the lap table, because MySQL cannot partition InnoDB tables that have foreign keys; the trade-off is documented.
- **Auditability:** fixed and immutable audit log of changes to sensitive tables; the log cannot be updated or deleted by any application account.
- **Usability:** responsive web interface with filtering, sorting and clear error messages (database rule messages are shown to the user).
- **Reproducibility:** schema, sample data, tests and seed scripts are in the repository and the whole system starts with `docker compose up` from a clean machine.

### User roles and access

Access is enforced by MySQL accounts with GRANTs on views and procedures, plus an application-level role stored in the user table. For row-level access, filtered views (using a stored function that reads the session's team id) and server-side queries with the team id from the session select only the rows that the user may see (for example, the manager of Team A cannot see sensitive records of Team B).

| Data | Public user | Steward | Team manager | Admin |
|------|:-----------:|:-------:|:------------:|:-----:|
| Results, standings, calendar | Yes | Yes | Yes | Yes |
| Public performance statistics | Yes | Yes | Yes | Yes |
| Detailed performance (laps, pit stops) | - | All teams | Own team | Yes |
| Incidents and penalties | Final penalties only | Create / edit until the race is finalized | View own team | Yes |
| Contracts, finances, sponsors | - | - | Own team | Yes |
| Cost-cap status | - | All teams (read) | Own team | Yes |
| Users, roles, audit log | - | - | - | Yes |

---

## 3. Planned Core Entities

Preliminary outline; to be refined and normalized to 3NF in the design document (ERD, DDL, indexes).

| Entity | Key attributes (preliminary) | Expected relationships |
|--------|------------------------------|------------------------|
| Season | season_id, year, start_date, end_date, cost_cap_amount | 1-N Race |
| Track | track_id, name, country, length_km, laps | 1-N Race |
| Team | team_id, name, base_country, founded_year | 1-N Staff, 1-N Car, N-M Driver via Contract |
| Driver | driver_id, name, nationality, date_of_birth, license_no | N-M Team via Contract; N-M Race via Race Result |
| Contract | contract_id, driver_id, team_id, season_id, role (race / reserve), salary, start_date, end_date | Associative entity Driver-Team |
| Staff | staff_id, team_id, name, role | N-1 Team |
| Car | car_id, team_id, season_id, car_number, chassis, engine_supplier | N-1 Team, 1-N Race Result |
| Points Scheme | position, points | Lookup used by the classification view |
| Race | race_id, season_id, track_id, race_date, round_no, **status** (scheduled / completed / finalized) | 1-N Qualifying Result, Race Result, Lap, Pit Stop, Penalty |
| Qualifying Result | race_id, driver_id, car_id, q1/q2/q3 times, quali_pos | Associative entity Driver-Race |
| Race Result | race_id, driver_id, car_id, grid_pos, laps_completed, total_time_ms, status (FIN / DNF / DNS / DSQ) | Associative entity Driver-Race |
| Final Result | race_id, driver_id, final_pos, adjusted_time_ms, points, status | Locked snapshot written by `sp_finalize_race` |
| Lap | race_id, driver_id, lap_no, lap_time_ms | N-1 Race, Driver |
| Pit Stop | race_id, driver_id, stop_no, lap_no, duration_ms | N-1 Race, Driver |
| Penalty | penalty_id, race_id, driver_id, type, time_penalty_s, penalty_points, description, issued_by | N-1 Race, Driver |
| Driver Ban | ban_id, driver_id, penalty_id, banned_race_id, status (pending / scheduled / served) | N-1 Driver, Penalty, Race |
| Penalty Point Reset | reset_id, driver_id, ban_id, reset_date | N-1 Driver |
| Sponsor | sponsor_id, name, industry | N-M Team via Team Sponsorship |
| Team Sponsorship | team_id, sponsor_id, season_id, amount | Junction Team-Sponsor-Season |
| Expense Category | category_id, name, counts_toward_cap | 1-N Expense |
| Expense | expense_id, team_id, season_id, category_id, amount, expense_date | N-1 Team, Season, Category |
| Cost Cap Breach | breach_id, team_id, season_id, spend, cap, overspend_pct, severity (minor / material), points_deduction | N-1 Team, Season |
| Ticket Sale | sale_id, race_id, tier, quantity, price, sale_date | N-1 Race |
| App User | user_id, username, password_hash, role, team_id | Optional link to Team |
| Audit Log | log_id, app_user_id, db_account, table_name, action, row_pk, old_values, new_values, changed_at | Written by triggers; immutable |

---

## Tech Stack

| Layer | Choice | Notes |
|-------|--------|-------|
| Database | MySQL 8.4 LTS (InnoDB) | MySQL Workbench for the ERD and queries; scripts in the repository are the source of truth |
| Back end | Python 3.12, Flask 3.x | Parameterised queries through the MySQL connector, bcrypt for passwords, CSRF protection |
| Front end | HTML, CSS, JavaScript, Bootstrap 5.3, Chart.js 4.x | Dashboards and CRUD pages; libraries stored locally so the demo works offline |
| Deployment | Docker Compose (MySQL + Flask/gunicorn) | One command start from a clean machine |
| Version control | GitHub (public repository) | Branch per deliverable, pull-request review |
| Testing | SQL test scripts, pytest, manual test matrix | Constraint, trigger and role-permission tests |

---

## 4. Team Members and Roles

Each member owns sections of the project: builds them, documents them in the report and slides, and presents them. Another member reviews every deliverable.

| Member | Primary role | Sections owned |
|--------|--------------|----------------|
| Le Huy Tam | Database design lead | ERD, DDL, normalization to 3NF; business rules (contracts, penalties and bans, finalization and locking) |
| Nguyen Hong Khanh | Database programming | Views and reports, seed data, calendar validation, cost cap, audit log, performance tuning |
| Nguyen Trong Nhan | Back end and security | Proposal and requirements, Flask back end, authentication, MySQL roles and grants, Docker deployment, large test dataset |
| Nguyen The Minh Duc | Front end, testing, documentation | Web interface and dashboards, test plan and execution, report and slide integration, demo |

Everyone contributes to testing and documentation, and supports the others when needed.

---

## 5. Expected Project Timeline

| Date (2026) | Milestone | Planned activities |
|-------------|-----------|--------------------|
| Dec 13 | Team registration and topic selection | Propose ideas, create the GitHub repository, add collaborators, submit README and link |
| Dec 14-21 | Requirements and peer review | Finalise requirements, review other teams' proposals, resolve the feedback issue, publish proposal v2 |
| Dec 21-22 | Design | ERD, 3NF normalization, DDL scripts, indexes, Flask skeleton, API contract |
| Dec 22-24 | Implementation | Seed data, views, procedures, triggers, audit log, roles and grants, web pages |
| Dec 24-25 | Testing and tuning | Constraint and role tests, generated large dataset, `EXPLAIN` before/after, dashboards, bug fixes; code freeze Dec 25 |
| Dec 26 | Report and slides final | Report (PDF) and slides (PDF) complete, demo script, first rehearsal |
| Dec 27 | Final submission | Last rehearsals, submission of report, slides and documented code on GitHub (tag `v1.0`) |
| Dec 28 | Final presentation | 10-15 minute demo: CRUD, reports, admin functions; Q&A |

---

## Revision notes (v2)

Changes made after the peer review on the project issue:

1. **Penalty points and bans:** moved from a trigger on `PENALTY` to the transactional procedure `sp_record_penalty`; bans stored in `driver_ban`; points reset by a `penalty_point_reset` marker instead of deleting rows.
2. **Audit user tracking:** the application user is passed to triggers through the session variable `@app_user_id` (set and reset by Flask per request) and through `p_user_id` in critical procedures; `CURRENT_USER()` is stored as well.
3. **Passwords:** hashed in Python with bcrypt, not with MySQL functions; wording changed from "hash and encrypt" to hashing only.
4. **Missing tables and columns added:** `qualifying_result`, `final_result`, `race.status`.
5. **3NF:** `sponsor` and `team` joined by the junction table `team_sponsorship`; `expense_category` separated from `expense`; `pit_stop` separated from `lap`.
6. **Numbering:** FR7 added (season cost cap), so FR1-FR9 are continuous.
7. **Scope:** season cost cap ties expenses and sponsors to the racing rules.
8. **Our own review:** 12 penalty points now means *reaching* 12 everywhere; partitioning is evaluated on a copy because MySQL cannot partition tables with foreign keys; "car parts" removed from the access matrix; foreign keys use `RESTRICT`; MySQL 8.4 LTS specified; typos fixed.

---

## References

- ESPN. "How do F1 penalties work?" espn.com/racing/story/_/id/45508089
- Formula 1. "The beginner's guide to F1 penalties." formula1.com/en/latest/article/the-beginners-guide-to-f1-penalties.5lne3FfE8IXpGOagsmfq90
- FIA. 2026 F1 penalty guidelines. fia.com/sites/default/files/2026_f1_penalty_guidelines.pdf
- Planet F1. "FIA data highlights frequency of controversial F1 penalties." planetf1.com
- Motorsport Magazine. "What is Formula 1's cost cap?" motorsportmagazine.com
- FIA. Cost Cap Administration. fia.com/node/43973
- Racing League Tools (overtake.gg/downloads/racing-league-tools.71004); Racey (g2.com/sellers/racey)
