# RLMS - Racing League Management System

**Final Report**

*Submitted in partial fulfillment of the requirements for the Term Project of*
**COMP3030: Databases and Database Systems**

| Group maxVinStappen | Student ID |
| --- | --- |
| Le Huy Tam | V202502500 |
| Nguyen Hong Khanh | V202502310 |
| Nguyen Trong Nhan | V202502098 |
| Nguyen The Minh Duc | V202502045 |

- **GitHub:** <https://github.com/tamhuylelht-coder/VinUni-database-project-maxVinStappen>
- **Under the supervision of:** Dr. Le Duy Dung
- **Teaching Assistants:** Nguyen Xuan Tung, Nguyen Thi Ha Lan

![VinUniversity](../report/figures/vinuni.png)

College of Engineering and Computer Science, VinUniversity, January 1, 2027

## 1 Motivation & Problem Definition

### 1.1 Motivation

Racing leagues are governed by rules that depend on each other. A penalty issued after a race changes the finishing order, the new order changes the championship points, and repeated penalties lead to a race ban [3]. Team spending is also limited by a cost cap [2]. When these rules are applied by hand, for example in spreadsheets, one correction can require changes in several places, and it is difficult to see who made them.

This domain is well suited to a relational database. Contracts must not overlap in time, race classifications must stay consistent with penalties, and results must stop changing after the stewards confirm them. Financial data must also be visible only to the team that owns it. Student projects often handle such rules in application code and use the database only for storage.

The motivation of this project is therefore twofold. First, RLMS aims to show that a database can enforce the rules of a league itself, through constraints, views, procedures, triggers and roles. Second, the project aims to provide a system that others can rebuild and inspect. All data are generated and do not describe any real team or driver.

### 1.2 Problem Definition

The problem addressed by this project is the lack of a small and reproducible league management system in which the database, and not the user, keeps the rules consistent. Five specific problems must be solved:

- **Changing results:** Positions must reflect the latest penalties, and they must stop changing once a race is finalized.
- **Overlapping contracts:** A driver cannot have two contracts at the same time. A `CHECK` constraint sees only one row and cannot detect the conflict.
- **Penalty points and bans:** Points expire after 12 months, and a driver who reaches 12 active points must miss the next race.
- **Sensitive data:** Contracts and expenses must be visible only to certain roles, and every change must be traceable to a user.
- **Disconnected finances:** Expenses should influence the championship through a season cost cap.

The goal is to design a relational database and a web interface that solve these problems together. The database is responsible for correctness and consistency, while the application handles login, forms and charts.

The project makes the following assumptions:

- **Finality:** Results cannot change after a race is finalized. Appeals are not modeled.
- **Penalty points:** A served ban clears all points of the driver. The real rules deduct 12 points [3].
- **Cost cap:** Cap amounts and points deductions are fictional values inspired by the FIA breach categories [2].
- **Data:** All records are generated and do not describe any real team or driver.
- **Exclusions:** Sponsors, staff, cars and ticket sales are not part of the database.

## 2 Database Design

The design of the RLMS database begins with the requirements of the league and ends with a schema that MySQL can run. This chapter presents the functional and non-functional requirements, the Entity-Relationship Diagram, the normalization proof and an overview of the Data Definition Language (DDL). Each step builds on the one before it.

### 2.1 Requirements

#### 2.1.1 Functional Requirements

Functional requirements describe what the database must do for the league. In RLMS they go beyond storing records: the database also derives race classifications, applies penalty and contract rules, and controls when a result becomes final. The identifiers FR1 to FR10 follow the project proposal.

##### Entity Management (FR1)

The database shall support the management of all league records:

- Create, read, update and delete seasons, tracks, races, teams, drivers, contracts, expenses and users
- Search, filter and sort these records on the website, with parameterized SQL for every query

##### Race Results and Standings (FR2)

The database shall derive every classification from recorded facts:

- Record the qualifying and race result of each driver in each race
- Calculate provisional positions and points from race times, time penalties, disqualifications and the points scheme
- Calculate driver and constructor standings from finalized races only

##### Race Calendar (FR3)

The calendar of a season shall be free of conflicts:

- Schedule races for a season with a round number, a track and a date
- Reject a repeated round number, track or date within the same season

##### Contract Management (FR4)

Contracts link drivers to teams over time and shall follow the league rules:

- Record race and reserve contracts, including open-ended contracts
- Reject overlapping contracts for the same driver
- Reject more than two race drivers for one team at the same time

##### Penalties and Race Bans (FR5)

The database shall apply the consequences of steward decisions:

- Record time penalties, penalty points and disqualifications
- Ban a driver from the next race when 12 active penalty points are reached within 12 months
- Clear the points of a driver once the ban has been served
- Reject the entry of a banned driver in the banned race

##### Race Finalization (FR6)

Results shall stop changing after the stewards confirm them:

- Save the final position of each classified driver
- Mark the bans of the race as served
- Lock the results and penalties of the race

##### Season Cost Cap (FR7)

Team spending shall influence the championship:

- Compare the eligible spending of each team with the cap of the season
- Flag each breach as minor or material and deduct constructor points

##### Reporting and Dashboards (FR8 and FR10)

The database shall provide the figures shown in reports and dashboards:

- Daily, monthly and annual expenses of each team
- Standings, fastest laps, average pit-stop times and teammate comparisons
- Charts of standings, spending against the cap and performance statistics on the web dashboard

##### Authentication and Auditing (FR9)

Access and changes shall be traceable to a user:

- Authenticate users and restrict their actions according to their role
- Write every change to results, penalties, contracts, expenses and users to an immutable audit log

#### 2.1.2 Non-Functional Requirements

Non-functional requirements define the qualities the system must keep while it provides the functions above.

##### Database and Performance

- Use MySQL 8.4 with the InnoDB storage engine
- Keep the schema in Third Normal Form (3NF) and document every exception
- Support frequent queries with composite indexes, and compare query plans and timings before and after indexing on several hundred thousand laps

##### Security

- Hash passwords with bcrypt [5] in Python, so that plaintext passwords never reach MySQL
- Use prepared statements to prevent SQL injection
- Provide one MySQL account per role, with access through views and procedures

##### Reliability and Auditability

- Enforce rules with keys, `NOT NULL`, `UNIQUE` and `CHECK` constraints
- Run updates with several steps in one transaction
- Prevent every application account from changing or deleting audit records

##### Usability and Reproducibility

- Provide a responsive web interface with filtering, sorting and readable error messages
- Keep the schema, sample data and tests in the repository, so that the system can be rebuilt on a clean MySQL server

### 2.2 Entity-Relationship Diagram

Figure 2.1 presents the Entity-Relationship Diagram (ERD) of the RLMS database. It shows the 14 entities, their attributes and the 18 foreign keys that connect them. The diagram is the foundation of the design: the tables, columns and relationships in the following sections are taken directly from it.

**League Workflow Overview:**

- A season contains races, and each race takes place at one track
- Teams sign drivers through contracts with a start date and an optional end date
- Each driver who enters a race receives one result and a set of laps
- Stewards record penalties, which change the provisional classification
- A driver who reaches 12 active points receives a ban for the next race
- Finalizing a race fixes its positions, which then count toward the standings
- Team expenses are compared with the cost cap of the season

![Entity-Relationship Diagram of the RLMS Database](../report/figures/erd.svg)

**Figure 2.1: Entity-Relationship Diagram of the RLMS Database**

#### 2.2.1 Season Calendar

The `race` table connects a season to a track and stores the round number, the date and the status of the race. A season has many races, and a track can host races in many seasons.

#### 2.2.2 Driver Contracts

Drivers and teams have a many-to-many relationship over time. The `contract` table resolves it and stores the role, salary and dates of each agreement.

#### 2.2.3 Results and Laps

The `race_result` table resolves the many-to-many relationship between drivers and races. It also stores the team, because a driver can change teams during a season. The `lap` table stores one row for each lap of a driver in a race, with an optional pit-stop time.

#### 2.2.4 Penalties and Bans

Each row in `penalty` refers to the race, the driver and the user who issued the decision. A penalty leads to at most one row in `driver_ban`, so this is the only one-to-one relationship in the diagram. The ban refers to the race that the driver must miss.

#### 2.2.5 Team Expenses

The `expense` table assigns each cost to one team and one season. The cap itself is stored in `season`, because every team has the same limit in a given season.

#### 2.2.6 Users and Audit Log

Accounts are stored in `app_user`, with an optional link to a team for team managers. Each row in `audit_log` can refer to the user who made the change. This link is optional because a change can also be made outside the application.

### 2.3 Normalization Proof

Normalization removes repeated facts, so that each fact is stored in one place and cannot contradict itself [1]. Table 2.1 summarizes how the RLMS schema meets the first three normal forms. The sections after it explain each form and the one deliberate exception.

**Table 2.1: Normalization Analysis of the RLMS Database Schema**

| Normal Form | Details |
| --- | --- |
| **1NF** | • **Single values:** Each column stores one value (e.g., `lap_time_ms = 81250`).<br>• **No repeating groups:** Laps are rows in `lap`, not a list in `race_result`.<br>• **Primary keys:** Every table has one (e.g., `race_id`, `driver_id` and `lap_no` in `lap`). |
| **2NF** | • **1NF satisfied:** All 14 tables meet First Normal Form.<br>• **No partial dependency:** A race time depends on both the race and the driver, while the name of the driver depends on the driver alone and stays in `driver`. |
| **3NF** | • **No transitive dependency:** Points depend on a position, so they are kept in `points_scheme` and not in `race_result`.<br>• **One exception:** `driver_ban.status` can be derived from `served_on`. A `CHECK` constraint keeps the two consistent. |

#### 2.3.1 First Normal Form

A table is in First Normal Form (1NF) when every column holds a single value and a key identifies every row. All 14 tables have a primary key and contain no lists or repeated columns.

The `audit_log` table needs a short explanation, because `old_values` and `new_values` contain JSON. Each value is a copy of a changed row. It is written once, read as a whole and never searched by its contents, so the design treats it as a single value.

#### 2.3.2 Second Normal Form

A table is in Second Normal Form (2NF) when it is in 1NF and no non-key column depends on only part of a composite key. Eleven tables have only single-column candidate keys and therefore satisfy this rule directly. The other three tables were checked individually:

- **race_result:** Every value describes one driver in one race, so it depends on both `race_id` and `driver_id`. The team belongs here because it can differ between races.
- **lap:** The lap time and pit-stop time depend on the race, the driver and the lap number together.
- **race:** The round number, track and date each identify a race within a season. The only column outside these keys is `status`, which depends on the whole race.

#### 2.3.3 Third Normal Form

A table is in Third Normal Form (3NF) when it is in 2NF and no non-key column depends on another non-key column [6]. Storing points in `race_result` would break this rule through the following chain:

> (`race_id`, `driver_id`) → `final_pos` → `points`

The points value depends on the position and is therefore read from `points_scheme`. Table 2.2 lists the candidate keys of every table and the columns that each key determines.

**Table 2.2: Candidate Keys and Functional Dependencies**

| Table | Candidate Keys | Determined Columns | 3NF |
| --- | --- | --- | --- |
| season | `season_id`; `year` | start and end date, cost cap | Yes |
| track | `track_id`; `name` | country, length, laps | Yes |
| race | `race_id`; `season_id` with `round_no`, `track_id` or `race_date` | status and the other key columns | Yes |
| points_scheme | `position` | points | Yes |
| team | `team_id`; `name` | base country, founded year | Yes |
| driver | `driver_id`; `license_no` | name, nationality, date of birth | Yes |
| contract | `contract_id` | driver, team, role, salary, dates | Yes |
| race_result | (`race_id`, `driver_id`) | team, qualifying, grid, laps, time, status, final position | Yes |
| lap | (`race_id`, `driver_id`, `lap_no`) | lap time, pit-stop time | Yes |
| penalty | `penalty_id` | race, driver, issuer, description, time, points, disqualification, issue time | Yes |
| driver_ban | `ban_id`; `penalty_id` | banned race, status, served time | Exception |
| expense | `expense_id` | team, season, category, amount, date, description | Yes |
| app_user | `user_id`; `username` | password hash, role, team, creation time | Yes |
| audit_log | `log_id` | user, account, table, action, row key, values, time | Yes |

Three decisions need further justification:

- **Deliberate exception:** A ban with a served time is served, and a ban without one is scheduled. The `status` column of `driver_ban` therefore repeats information. It is kept because it makes queries easier to read, and the database rejects any row in which the two columns disagree.
- **Stored calculated value:** The column `race_result.final_pos` can be calculated from race times and penalties. It depends on the full key, so it does not break 3NF. It is stored as the official result of a finalized race.
- **Dates and seasons:** An expense date does not determine the season, because a team can pay for a season before it starts. The season is therefore stored with each expense.

### 2.4 Data Definition Language

Table 2.3 summarizes the SQL constructs that turn the ERD into a MySQL schema. The database statements set one character encoding for all text, and strict SQL mode rejects invalid values instead of adjusting them silently. All tables use InnoDB, which provides transactions and foreign-key checks [4].

**Table 2.3: SQL Constructs Used in the RLMS Database Schema**

| Category | Statements Used | Details |
| --- | --- | --- |
| Database | `CREATE DATABASE`, `USE` | Creates the `rlms` database with `utf8mb4` encoding; strict SQL mode is set in the server configuration |
| Tables | `CREATE TABLE` | 14 tables that use the InnoDB engine |
| Constraints | `FOREIGN KEY`, `UNIQUE`, `CHECK`, `NOT NULL`, `ENUM` | 18 foreign keys, 10 unique keys and 21 `CHECK` constraints |
| Indexes | `CREATE INDEX` | Three composite indexes for laps, penalties and expenses |
| Partitions | `PARTITION BY RANGE` | A partitioned copy of the `lap` table for performance tests |
| Views | `CREATE VIEW` | Five views for results and league rules, six views for reports, and two views that limit access to penalties and contracts |
| Procedures | `CREATE PROCEDURE` | Recording a penalty, finalizing a race and scheduling a race |
| Triggers | `CREATE TRIGGER` | Contract rules, banned drivers, locks on finalized races and audit logging |
| Accounts and grants | `CREATE USER`, `GRANT` | One account per role and one for login, each with only the rights it needs |

The complete scripts are kept in the project repository, in the folder `db`. The scripts were run in order on an empty MySQL 8.4 server without errors, and all resulting columns match the ERD.

The tables support the procedures, triggers and accounts built on them. For example, `race.status` allows a trigger to recognize a finalized race, and `audit_log` receives its rows from the audit triggers. Sections 3.4, 3.5 and 5.4 describe these objects.

### 2.5 Design Rationale

The main design decisions and their reasons are listed below:

- **Associative tables:** `contract` and `race_result` resolve the many-to-many relationships and hold the facts that belong to them, such as salary and race time.
- **Choice of keys:** `race_result` and `lap` use composite keys that identify a row naturally and prevent duplicates. Most other tables use short generated keys, because names can change.
- **Separate ban table:** Penalties are never deleted when points expire. Bans are recorded in `driver_ban`, so the history stays complete. The driver is found through the penalty, since storing the driver twice could create conflicting data.
- **Official results:** A view calculates positions until the race is finalized. The positions are then stored in `final_pos`, which fixes the official order.
- **Pit stops:** At most one pit stop is recorded per lap. A nullable column in `lap` is therefore sufficient, and no separate table is needed.
- **Expense categories:** The list is short and fixed, so it uses `ENUM`. A lookup table would be more suitable if administrators had to edit the categories.

## 3 Implementation of Entities

### 3.1 Entities

This chapter describes the database objects that implement the ERD. The 14 entities cover five areas: the season calendar, contracts and results, penalties, finance, and user accounts with auditing. Table 3.1 lists each entity with its primary key and its most important columns.

**Table 3.1: Database Entities and Key Columns**

| Entity | Primary Key | Key Columns |
| --- | --- | --- |
| season | `season_id` | year (UNIQUE), start and end date, cost cap amount |
| track | `track_id` | name (UNIQUE), country, length, laps |
| race | `race_id` | season, track, round number, date, status (ENUM) |
| points_scheme | `position` | points |
| team | `team_id` | name (UNIQUE), base country, founded year |
| driver | `driver_id` | name, nationality, date of birth, license number (UNIQUE) |
| contract | `contract_id` | driver, team, role (ENUM), salary, start and end date |
| race_result | `race_id`, `driver_id` | team, qualifying time and position, grid position, laps, total time, status (ENUM), final position |
| lap | `race_id`, `driver_id`, `lap_no` | lap time, pit-stop duration |
| penalty | `penalty_id` | race, driver, issuer, description, time penalty, penalty points, disqualification, issue time |
| driver_ban | `ban_id` | penalty (UNIQUE), banned race, status (ENUM), served time |
| expense | `expense_id` | team, season, category (ENUM), amount, date, description |
| app_user | `user_id` | username (UNIQUE), password hash, role (ENUM), team, creation time |
| audit_log | `log_id` | user, database account, table, action, row key, old and new values (JSON), change time |

Data types were chosen to match the meaning of each value:

- **Money:** `DECIMAL(14,2)` stores exact amounts and avoids rounding errors.
- **Race times:** Whole milliseconds are stored as integers, which can be added and compared directly.
- **Audit log key:** `BIGINT` is used because the log grows with every change.

The entities are connected by the 18 foreign keys in Table 3.2. The `points_scheme` table has none, because it is a lookup table read by the views.

**Table 3.2: Foreign Keys of the RLMS Database**

| Child Table | Foreign Key and Parent Table | Cardinality |
| --- | --- | --- |
| race | `season_id` to season; `track_id` to track | 1-N each |
| contract | `driver_id` to driver; `team_id` to team | 1-N each |
| race_result | `race_id` to race; `driver_id` to driver; `team_id` to team | 1-N each |
| lap | `race_id` to race; `driver_id` to driver | 1-N each |
| penalty | `race_id` to race; `driver_id` to driver; `issued_by` to app_user | 1-N each |
| driver_ban | `penalty_id` to penalty | 1-1 (unique) |
| driver_ban | `banned_race_id` to race | 1-N |
| expense | `team_id` to team; `season_id` to season | 1-N each |
| app_user | `team_id` to team | 1-N, optional |
| audit_log | `app_user_id` to app_user | 1-N, optional |

### 3.2 Constraints

Constraints keep invalid data out of the database, regardless of which application writes to it. Primary keys identify each row, and foreign keys prevent a row from referring to a record that does not exist. Every foreign key uses `ON DELETE RESTRICT`. MySQL does not activate triggers for rows changed by a cascade [4], so a cascading delete would bypass the audit log. Table 3.3 provides a summary.

**Table 3.3: Database Constraint Summary**

| Constraint Type | Count | Details |
| --- | --- | --- |
| Primary Keys | 14 | 12 single-column keys; 2 composite keys (`race_result`, `lap`) |
| Foreign Keys | 18 | All with `ON DELETE RESTRICT`; 2 are optional (`app_user.team_id`, `audit_log.app_user_id`) |
| Unique | 10 | 6 single-column keys; 3 composite keys on `race` for the round, track and date within a season; 1 composite key on `race_result` for the final position within a race |
| CHECK | 21 | Date order, non-negative times and amounts, positive positions and lap numbers, penalty points from 0 to 12, ban status, complete data for finished drivers, and a team for each team manager |
| NOT NULL | Multiple | Mandatory attributes in all tables |
| DEFAULT | 8 | Creation timestamps, initial statuses and penalty values |

Some columns stay empty by design because their value is not known at first. A final position is empty until the race is finalized, and the end date of an open-ended contract is empty. Fixed lists of values use the `ENUM` type, as shown in Table 3.4.

**Table 3.4: ENUM Columns and Their Values**

| Column | Allowed Values |
| --- | --- |
| `race.status` | scheduled, completed, finalized |
| `contract.role` | race, reserve |
| `race_result.status` | finished, dnf (did not finish), dns (did not start) |
| `driver_ban.status` | scheduled, served |
| `expense.category` | staff, aerodynamics, power_unit, logistics, marketing, driver_salary |
| `app_user.role` | public, steward, manager, admin |

A `CHECK` constraint can examine only one row. Rules that compare several rows, such as overlapping contracts or the limit of two race drivers, are therefore enforced by triggers.

### 3.3 Views

Views hold the calculations that several parts of the application share. A new penalty or expense appears in the results immediately, because no total is stored and updated separately. Views also allow a role to read a result without access to the tables behind it.

#### Results and League Rules

Table 3.5 describes the five views that apply the league rules.

**Table 3.5: Views for Results and League Rules**

| View | Purpose | Sources | Key Columns |
| --- | --- | --- | --- |
| `v_race_classification` | Order and points of each race after penalties | race_result, penalty, points_scheme | adjusted_time_ms, provisional_pos, provisional_points |
| `v_driver_standings` | Driver ranking per season | race_result, race, driver, points_scheme | total_points, wins, standing |
| `v_constructor_standings` | Team ranking after the cost-cap deduction | race_result, race, points_scheme, v_cost_cap_status | race_points, points_deduction, total_points, wins, standing |
| `v_cost_cap_status` | Spending of each team against the cap | season, team, expense | spent, breach, points_deduction |
| `v_driver_active_points` | Penalty points that still count | driver, penalty, driver_ban | active_points |

These views apply the following rules:

- **Race order:** Drivers are ordered by completed laps, then by race time plus time penalties. The grid position breaks a tie.
- **Unclassified drivers:** Drivers who did not finish, did not start or were disqualified receive no position and no points.
- **Standings:** Only finalized races count, based on the stored final position. The number of wins separates equal points.
- **Cost cap:** Marketing and driver salaries are not counted. A breach of up to 5% is minor and costs 10 constructor points. A larger breach is material and costs 25 points.

#### Reports

Table 3.6 describes the six views that supply the reports and charts.

**Table 3.6: Views for Reports**

| View | Purpose | Sources | Key Columns |
| --- | --- | --- | --- |
| `v_team_daily_expense` | Expenses per day | expense | expense_date, total_amount |
| `v_team_monthly_expense` | Expenses per month | expense | expense_year, expense_month, total_amount |
| `v_team_annual_expense` | Expenses per calendar year | expense | expense_year, total_amount |
| `v_fastest_laps` | Fastest lap of each race | lap | driver_id, lap_no, lap_time_ms |
| `v_avg_pit_stop_by_team` | Pit stops per team and season | lap, race_result, race | pit_stops, avg_pit_ms |
| `v_teammate_comparison` | Teammates compared in each finalized race | race_result, race | final_pos_a, final_pos_b, quali_gap_ms |

The website shows the fastest laps and the average pit stops. The expense totals and the teammate comparison have no page yet and are read directly in MySQL.

#### Limited Access

Two more views, created with the accounts in `db/08_roles.sh`, show part of a table that a role may not read in full:

- `v_final_penalties` returns only the penalties of finalized races, for the public pages.
- `v_race_entries` returns the drivers with a contract on race day without their salaries, for the stewards.

### 3.4 Procedures

Some rules need several changes that must succeed or fail together. RLMS places them in stored procedures that run as one transaction. Table 3.7 shows the procedures.

**Table 3.7: Stored Procedures**

| Procedure | Purpose | Requirement |
| --- | --- | --- |
| `sp_record_penalty` | Records a penalty and creates a ban when the driver reaches 12 active points | FR5 |
| `sp_finalize_race` | Saves the final positions, marks the bans of the race as served and sets the race to finalized | FR6 |
| `sp_schedule_race` | Checks the round, track and date of a new race and returns a readable message if one is already used | FR3 |

The procedures take the following parameters. `OUT` parameters return values to the caller.

- `sp_schedule_race`: season, track, round and date; returns the new race ID.
- `sp_record_penalty`: race, driver, issuing user, reason, seconds, penalty points and disqualification; returns the penalty ID and, if a ban was created, the ban ID.
- `sp_finalize_race`: race.

The excerpt below from `sp_record_penalty` decides whether a ban is due. A driver with a scheduled ban does not receive a second one:

```sql
IF v_points >= 12 AND NOT EXISTS (
  SELECT 1 FROM driver_ban b
  JOIN penalty p ON b.penalty_id = p.penalty_id
  WHERE p.driver_id = p_driver
    AND b.status = 'scheduled'
) THEN
```

The ban applies to the next race that is not finalized and in which the driver has no result yet. If no such race exists, the procedure rejects the penalty and saves nothing.

The tests confirmed that a repeated round, track or date is rejected, that 12 points ban the driver from the next race, that a scheduled race cannot be finalized, and that a time penalty changes the final order.

### 3.5 Triggers

Triggers enforce the rules that compare a new row with existing rows. They apply to every change, including changes made outside the web application. Table 3.8 shows the 27 triggers by purpose.

**Table 3.8: Database Triggers**

| Trigger Group | Tables | Purpose |
| --- | --- | --- |
| Contract rules | contract | Rejects overlapping contracts and a third race driver |
| Banned drivers | race_result | Rejects a driver who is banned from the race |
| Result locks | race_result, penalty, race | Rejects changes after the race is finalized |
| Audit logging | race_result, penalty, contract, expense, app_user | Writes each change to the audit log |
| Audit protection | audit_log | Rejects updates and deletes on the log |

The names show the table and the event, for example `trg_contract_bi` for *before insert* on `contract`. Contracts have two triggers, results and penalties have three each, and finalized races have two. Fifteen triggers write the audit log and two protect it.

The excerpt below from `trg_result_bi` rejects a banned driver. The message is shown to the user:

```sql
IF EXISTS (
  SELECT 1 FROM driver_ban b
  JOIN penalty p ON p.penalty_id = b.penalty_id
  WHERE b.banned_race_id = NEW.race_id
    AND p.driver_id = NEW.driver_id
  FOR SHARE
) THEN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT =
    'This driver is banned from this race';
END IF;
```

The tests confirmed that overlapping contracts and a third race driver are rejected while a reserve driver is accepted. Results and penalties of a finalized race could not be updated or deleted, one insert, update and delete of an expense created three audit rows, and the audit log itself could not be changed.

## 4 Performance Tuning

The performance of RLMS depends mainly on the `lap` table, which grows with every driver and every race. This chapter describes the partitioning and indexing strategy and presents the measurements that test it.

### 4.1 Database Partitioning Strategy

The `lap` table is expected to be the largest table, with about 720,000 rows in the planned test dataset. MySQL does not support foreign keys on partitioned InnoDB tables [4]. Partitioning `lap` directly would therefore remove its referential integrity. RLMS keeps the original table unpartitioned and evaluates partitioning on a copy:

- **Implementation:** The copy `lap_part` has no foreign keys and is partitioned by `race_id`.
- **Structure:** Five partitions hold about 120 of the 600 generated races each.
- **Query behavior:** A query for one race reads only the partition that contains it. This was confirmed with `EXPLAIN` on the generated data.
- **Trade-off:** Any gain in speed must be weighed against the loss of foreign keys. For this reason, the copy is used only for measurement.

### 4.2 Indexing Strategy

Indexes were designed from the queries that the system runs often. InnoDB already indexes primary, unique and foreign keys. The primary key of `lap` begins with `race_id`, so it also supports queries for all laps of one race. Table 4.1 lists the three composite indexes added for other queries.

**Table 4.1: Composite Indexes**

| Index | Columns | Supported Query |
| --- | --- | --- |
| `ix_lap_driver` | driver_id, race_id, lap_time_ms, pit_duration_ms | Laps of one driver |
| `ix_penalty_driver` | driver_id, issued_at, penalty_points | Active penalty points |
| `ix_expense_team` | team_id, season_id, category, amount | Team spending |

The column order follows the structure of the queries. Columns used to select rows come first, and the values to be read come last. MySQL can then answer the query from the index without reading the table itself. Only three indexes are added, because every index also slows down inserts.

### 4.3 Server-Side Logic and Stored Procedures

RLMS keeps the league rules in the database, so that they also hold for changes made outside the web application. The application collects input, checks who the user is and displays results. Three kinds of database object carry the rules:

- **Views** calculate the provisional classification after penalties, both championship standings, the cost-cap status and the active penalty points. These values are derived from stored rows each time they are read, so they cannot fall out of date.
- **Stored procedures** handle actions that change several tables. `sp_schedule_race` checks a new race, `sp_record_penalty` records a penalty and creates a ban when one is due, and `sp_finalize_race` saves the final positions, serves the bans and locks the race.
- **Triggers** check single changes: overlapping contracts, a third race driver, a result for a banned driver, any change to a finalized race, and the audit log.

Each procedure runs as one transaction and rolls back completely if a step fails. It also locks the rows it depends on with `SELECT ... FOR UPDATE`, so two users cannot pass the same check at the same time.

This design has a cost. Rules written in SQL are tied to MySQL and are harder to debug than Python code. It was chosen for consistency, and no speed comparison with application code was made.

### 4.4 Query Optimization Evidence

Each query was run with `EXPLAIN ANALYZE` on the generated dataset, first with its index set to `INVISIBLE` and then with it visible. The times are medians of five runs after one warm-up run.

**Table 4.2: Query Performance Before and After Indexing**

| Query | Index | Rows Read (Before / After) | Time Before | Time After |
| --- | --- | --- | --- | --- |
| Laps of one driver | `ix_lap_driver` | 712,279 / 9,929 | 168 ms | 1.88 ms |
| Active points of one driver | `ix_penalty_driver` | 6,000 / 10 | 1.53 ms | 0.029 ms |
| Spending of one team | `ix_expense_team` | 2,880 / 288 | 3.35 ms | 0.139 ms |

The laps query shows the largest change. Without the index, MySQL reads the whole table and discards every row of the other drivers:

```text
-> Filter: (lap.driver_id = 59)
   (actual time=40.5..168 rows=9929 loops=1)
    -> Table scan on lap
       (actual time=0.85..129 rows=712279 loops=1)
```

With the index, MySQL goes directly to the rows of the driver. The index holds every column that the query reads, so the table itself is not touched:

```text
-> Covering index lookup on lap using ix_lap_driver (driver_id=59)
   (actual time=0.222..1.88 rows=9929 loops=1)
```

The other two queries improve for the same reason. Before indexing, the penalty query scanned the whole table, and the expense query read the rows of all ten teams in the season.

Partitioning was tested by reading all 1,302 laps of one race. `lap` took 0.256 ms and `lap_part` took 0.285 ms, although `EXPLAIN` shows that only partition `p3` was read. The primary key of both tables begins with `race_id`, so both already read only the rows of that race.

### 4.5 Load Testing

The measurements need far more data than the demonstration database holds. The script `db/perf/big_generate.py` therefore generates a separate dataset and loads it into a second MySQL 8.4 server, so the demonstration data is never affected. A fixed random seed makes every run produce the same data.

The dataset covers 25 seasons of 24 races each, with 20 drivers in every race drawn from a pool of 100. This gives:

- **Laps:** 712,279 rows in `lap`, the same rows as in `lap_part`.
- **Results:** 12,000 rows in `race_result` for 600 races.
- **Penalties and expenses:** 6,000 rows in `penalty` and 72,000 rows in `expense`.

The data is loaded with multi-row `INSERT` statements of at most 5,000 rows, each committed as one transaction. Indexes and foreign keys are in place during the load, as they are in normal operation. Triggers and procedures are not installed on this server, so the figures do not include their cost.

Loading all tables took 16.7 seconds, and copying `lap` into `lap_part` took a further 5.1 seconds. Both figures come from one run on a development laptop with MySQL in Docker. They describe a single bulk load, not the behavior of the system under concurrent users.

### 4.6 Summary

The measurements give three findings:

- **Composite indexes matter for queries that the primary key cannot serve.** The three indexed queries became about 24 to 89 times faster and examined far fewer rows.
- **Partitioning by `race_id` brought no measurable gain.** The primary key already serves queries for one race, and partitioning would cost the foreign keys of `lap`. RLMS therefore keeps the unpartitioned table.
- **The planned data volume is manageable.** More than 700,000 laps and the related rows loaded in under 20 seconds.

These results come from one laptop with data in memory and one user at a time. The absolute gain for penalties and expenses is only a few milliseconds, and the extra cost of the indexes on inserts was not measured.

## 5 Security Configuration

RLMS stores contracts, expenses and penalty decisions that must not be visible to every user. Security is therefore applied in both the application and the database. This chapter describes how users are identified, what each role may do and how changes are recorded.

### 5.1 Authentication

Users sign in with a username and a password. The application reads the account through a prepared statement and compares the password with the stored hash. An unknown username and a wrong password give the same message. In both cases one hash is calculated, so the response time does not reveal which usernames exist.

After a successful login, Flask keeps the user ID in a signed session cookie. The cookie has the following properties:

- **Signature:** The cookie is signed with a secret key, so a user cannot change the ID without being detected.
- **Timeout:** A session ends after 30 minutes without activity.
- **Browser protection:** `HttpOnly` hides the cookie from scripts, and `SameSite=Lax` keeps it out of forms sent from other websites.

The role and team are not stored in the cookie. They are read from `app_user` on every request, so a changed or deleted account loses its access immediately. Every form also carries a CSRF token, and a request without a valid token is rejected.

### 5.2 Password Protection

Passwords are hashed with the bcrypt algorithm [5] in Python before they are sent to MySQL. Hashing works in one direction only, so the original password cannot be read from the database. The `password_hash` column stores the result.

Each hash contains its own random salt, so two users with the same password have different hashes. The library `bcrypt` creates and checks the hashes with a cost factor of 12:

```python
def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
```

New passwords must have between 8 and 72 bytes, because bcrypt reads at most 72 bytes. The rule applies to the user form and to the command that creates the first administrator. A login with a wrong password and a new password of five characters were both rejected in the tests. The audit triggers leave out the `password_hash` column, so hashes do not appear in the log.

### 5.3 Role-Based Access Control

Different users need different parts of the data. RLMS therefore defines four roles, and each role receives only the access it needs. Table 5.1 summarizes this access. Team managers see only the rows of their own team.

**Table 5.1: Access to League Data by Role**

| Data | Public | Steward | Team Manager | Admin |
| --- | --- | --- | --- | --- |
| Results, standings, calendar | Yes | Yes | Yes | Yes |
| Public performance statistics | Yes | Yes | Yes | Yes |
| Laps and pit stops | No | No | Own team | Yes |
| Penalties and bans | Final only | Create until finalized | Final only | Yes |
| Contracts and expenses | No | No | Own team | Yes |
| Cost-cap status | No | View all teams | Own team | Yes |
| Users, roles, audit log | No | No | No | Yes |

### 5.4 Database-Level Security

The application checks the role of the user before it opens a protected page. The database checks it again, because each role connects through its own MySQL account. An error in the application therefore cannot give a role more rights than its account has. Table 5.2 lists the accounts, which the script `db/08_roles.sh` creates.

**Table 5.2: MySQL Accounts and Their Rights**

| Account | Used For | Rights |
| --- | --- | --- |
| `rlms_auth` | Login | Reads five columns of `app_user`, including the password hash |
| `rlms_public` | Public pages | Reads the calendar, results, standings and the penalties of finalized races |
| `rlms_steward` | Race decisions | Public rights; reads penalties, bans, active penalty points, race line-ups and the cost cap; enters results; runs `sp_record_penalty` and `sp_finalize_race` |
| `rlms_manager` | Team overview | Public rights; reads expenses, contracts, laps and the cost cap |
| `rlms_admin` | Records | Reads all tables; edits seasons, tracks, races, teams, drivers, contracts, expenses and users; runs `sp_schedule_race` |

Four details limit the rights further:

- **Procedures:** A steward cannot insert a penalty directly. The procedure is the only way, so the ban rule is always applied.
- **Columns:** Stewards have no right to write `race_result.final_pos`, and the administrator has no right to write `race.status`.
- **Public penalties:** The view `v_final_penalties` returns only the penalties of finalized races. The public account cannot read the `penalty` table.
- **Line-ups:** The view `v_race_entries` shows stewards which drivers have a contract on race day. It leaves out salaries, and stewards cannot read the `contract` table.

All values reach MySQL through prepared statements. The statement and its values are sent separately, so input from a form is never read as SQL. Table and column names cannot be sent this way. They are taken from a fixed list in the code.

The script `tests/nhan/check_roles.py` tests the accounts. It runs 8 statements that must be allowed and 21 that must be refused, such as a public user reading password hashes or an administrator deleting audit records. All 29 checks passed on MySQL 8.4 in Docker.

Two limits remain. MySQL has no row-level security, so the restriction of a manager to one team depends on the application. A steward also needs the right to change `race.status` in order to mark a race as completed. The website uses it only for that step, but the account itself could set a race to finalized without the procedure.

### 5.5 Auditing and Accountability

The `audit_log` table stores who changed a row, when it was changed, and its old and new values. A trigger sees only the shared MySQL account and not the user of the web application. Flask therefore sets the session variable `@app_user_id` on the database connection of each request, and the trigger copies it into the log.

Fifteen triggers write to the log, one after each insert, update and delete on `race_result`, `penalty`, `contract`, `expense` and `app_user`. Two further triggers reject every update and delete on `audit_log`. The password hash is never copied into the log.

The tests confirmed the following:

- One insert, update and delete of an expense produced three log rows with the acting user.
- A change made directly in MySQL was logged with an empty `app_user_id` and the database account.
- `UPDATE` and `DELETE` on the log were rejected with the message `The audit log cannot be changed`.
- A change that was rejected left no log row.

This is the row written when a steward recorded a penalty in a test run from the MySQL client, which is why the database account is `root`. The values are shortened to the main columns:

```text
log_id       5
app_user_id  2
db_account   root@127.0.0.1
table_name   penalty
action       INSERT
row_pk       penalty_id=33
new_values   {"race_id": 29, "driver_id": 3, "penalty_points": 2,
              "time_penalty_s": 5, "description": "Causing a collision"}
```

When the same step was made through the website, the log recorded the ID of the signed-in steward and the account `rlms_steward`.

The log has limits:

- An account with the `DROP` or `TRIGGER` privilege, such as `root`, can empty the table with `TRUNCATE` or remove the triggers. No application account has these privileges. A test confirmed that `root` can use `TRUNCATE`.
- `app_user_id` is only as reliable as the code that sets the variable.
- Changes to seasons, tracks, teams, drivers, races, bans, laps and the points scheme are not logged.
- Rejected attempts are not recorded.

### 5.6 Environment and Configuration Security

Passwords and keys are never written in the code. They are read from the file `docker/.env`, which Git ignores. The repository contains only `docker/.env.example`, which lists the variable names without values. The settings are protected in four ways:

- **Separate passwords:** The MySQL root account and the five application accounts each have their own password. A command in `docker/.env.example` fills the file with random values.
- **Missing values:** Docker Compose stops with a message if a password or the secret key is missing. The script that creates the accounts also rejects passwords shorter than 12 characters.
- **Root password:** Only the database container receives it. The web container receives the five application passwords and the secret key.
- **Network:** The database port is not published, and the website accepts connections only from the computer that runs it.

The website runs on HTTP, because the demonstration uses a single computer. A public installation would need HTTPS and the `Secure` cookie setting.

### 5.7 Summary

RLMS protects its data in several layers, so that one mistake does not open everything:

- **Identity:** Passwords are stored as salted bcrypt hashes. Sessions are signed, end after 30 minutes without activity, and every form carries a CSRF token.
- **Access:** Protected pages check the role, and each role also connects through its own MySQL account with limited rights.
- **Input:** Values reach MySQL only through prepared statements.
- **Accountability:** Triggers record changes to results, penalties, contracts, expenses and users, and no application account can change or delete the log.
- **Secrets:** Passwords and keys are read from a `docker/.env` file that is not committed, and the database port is not published.

The main limits are that team managers are separated only by the application, that the steward account could set a race to finalized without the procedure, and that the website uses HTTP.

## 6 End-to-End System Workflow

### 6.1 Overview

RLMS consists of a browser interface, a Flask application and a MySQL database. The application and the database run in two Docker containers, as shown in Figure 6.1.

![Architecture of the RLMS](../report/figures/architecture.svg)

**Figure 6.1: Architecture of the RLMS**

A request passes through the following steps:

1. Flask reads the session cookie and loads the user, role and team from the database.
2. A protected page checks the role and returns error 403 if it does not match.
3. The application connects with the MySQL account of the role and sets `@app_user_id` for the audit log.
4. The route runs prepared statements, reads views or calls a procedure.
5. A template turns the rows into a page, and the connection is closed.

Each request uses a new connection, so the user ID of one request cannot remain for another user. When a trigger or procedure rejects a change, its message is shown on the page. Common constraint errors, such as a name that is already used, have a fixed message in the application. All other database errors are written to the server log, and the user sees only a general message.

### 6.2 User Access and Authentication

Standings, the race calendar and race pages are open to everyone. All other pages require a login. After the login, the user is sent to the first page of the role, as shown in Table 6.1.

**Table 6.1: First Page and Protected Pages of Each Role**

| Role | First Page | Protected Pages |
| --- | --- | --- |
| Public | Standings | None |
| Steward | Race control | Race control, results, penalties, cost cap |
| Team manager | Team overview | Team overview |
| Admin | Overview | Overview, records, search, audit log |

A decorator on each protected route names the role that may open it:

```python
@bp.get('/manager')
@require_role('manager')
def overview():
    team = g.user['team_id']
```

The team comes from the account of the user and never from the address or a form. Adding another team ID to the address therefore has no effect. Figure 6.2 shows the login page after a failed attempt.

![Login page after a failed attempt](../evidence/tam/website/09-login-failed.png)

**Figure 6.2: Login Page After a Failed Attempt**

The browser tests confirmed this behavior. Visitors without a login received error 403 on protected pages, and two managers saw only the expenses of their own teams.

### 6.3 Role-Based Dashboard Routing

Each role starts on a page that shows its next task. Stewards and administrators work with races, drivers and teams instead of database tables.

**Steward.** Race control in Figure 6.3 lists the rounds that are not finalized, with the next action of each. It also shows active penalty points, coming bans and cost-cap breaches.

![Race control](../evidence/tam/website/01-race-control.png)

**Figure 6.3: First Page of a Steward**

**Administrator.** The overview lists gaps such as an incomplete line-up or a contract that ends soon, followed by the latest changes. Drivers, teams, seasons, tracks and races have their own pages. Figure 6.4 shows a driver with the current team, penalty points, contracts and results.

![Record page of a driver](../evidence/tam/website/06-driver.png)

**Figure 6.4: Record Page of a Driver**

**Team manager.** The overview in Figure 6.5 shows the budget, expenses, contracts, laps and pit stops of one team.

![Team overview](../evidence/tam/website/08-manager.png)

**Figure 6.5: Overview of a Team Manager**

Visitors and public users see the standings, the calendar and the race pages.

### 6.4 Race Data Entry

The steward opens a round from race control. The entry list in Figure 6.6 contains the drivers with a contract on race day, read from `v_race_entries`. Choosing a driver fills in the team, and a banned driver cannot be chosen.

![Entry list and result form](../evidence/tam/website/02-entry-list.png)

**Figure 6.6: Entry List and Result Form**

A result then takes the following path:

1. The steward enters the status, laps, positions and times. Times are written as `1:12:58.489`.
2. Flask checks the CSRF token and the role, and converts the times to milliseconds.
3. A prepared `INSERT` or `UPDATE` runs as `rlms_steward`.
4. `trg_result_bi` or `trg_result_bu` rejects a banned driver or a finalized race. `CHECK` constraints reject a finished driver without laps or a time.
5. `trg_audit_race_result_ai` or `_au` writes the change and the user to the audit log.
6. The page opens the next driver without a result. If the change was rejected, the form keeps its values and shows the reason.

When all results are saved, the steward marks the race as completed. Corrections are possible until it is finalized.

### 6.5 Penalties, Bans and Finalization

The demo data contains a driver with 10 active penalty points. Two more points cause a ban, as Figure 6.7 shows before the penalty is saved.

![Warning before a ban](../evidence/tam/website/03-ban-warning.png)

**Figure 6.7: Warning Before a Penalty That Causes a Ban**

1. The steward records the penalty. `sp_record_penalty` saves it, counts the active points and creates a ban for round 10 in the same transaction.
2. The driver is marked as banned in the entry list of round 10. A result sent anyway is rejected by `trg_result_bi`.
3. The review page shows missing results, the number of penalties and the provisional order, which already includes the time penalties.
4. `sp_finalize_race` saves the final positions, marks the bans of this race as served and sets the race to finalized.
5. From then on triggers reject every change to the results and penalties. The standings include the race, and its penalties become public.

A script repeated these steps through the website and confirmed the ban, the rejected result, the finalized race and the user in the audit log.

### 6.6 Finance and Cost Cap

An administrator adds an expense on the page of a team. The view `v_cost_cap_status` adds up the expenses of the season, without marketing and driver salaries, and compares the total with the cap. `v_constructor_standings` subtracts the deduction from the race points. Nothing is copied, so a new expense changes the standings immediately.

Table 6.2 shows the two breaches in the demo data. Both happened in 2025, when the cap was 135,000,000.

**Table 6.2: Effect of the Cost Cap in the 2025 Season**

| Team | Eligible Spending | Over the Cap | Race Points | Deduction | Final Points |
| --- | --- | --- | --- | --- | --- |
| Cobalt Works | 139,050,000 | 3% | 22 | 10 | 12 |
| Ember Motorsport | 147,150,000 | 9% | 105 | 25 | 80 |

Managers see these figures for their own team. Stewards compare all teams.

### 6.7 Summary

Every action follows the same path: the application checks the user and the role, the MySQL account limits the rights, and a procedure, trigger or constraint checks the league rule. The audit log then records changes to results, penalties, contracts, expenses and users. The website explains a rule before the user confirms an action, but the database decides.

## 7 Testing and Conclusion

### 7.1 Test Strategy and Results

The tests cover the rules in the database, the permissions of each role and the complete workflow in a browser. The rule tests start a temporary MySQL server and reload the schema before each case. Every rejected case also checks the exact message. Table 7.1 shows the results of January 1, 2027. No check failed.

**Table 7.1: Test Results**

| Test Suite | Covers | Passed |
| --- | --- | --- |
| Rule tests | 19 cases on contracts, calendar, penalties, standings, cost cap and audit log | 30 |
| Web tests | Login, role access, team isolation, CSRF, rejected forms | 89 |
| Account checks | Rights of the five MySQL accounts | 29 |
| Browser workflow | Complete workflow of every role, in groups of checks | 10 |
| Layout checks | 22 page checks at six widths from 320 to 1440 pixels | 22 |
| Demo script | Live demo through the website, then a reset | 24 |

Eight defects were recorded and seven are fixed. The most serious one listed a retired driver above the winner of a race that was not finalized yet. The query sorted by `position`, and MySQL used the column of that name in `points_scheme` instead of the calculated position. Other defects concerned usability: rejected forms came back empty, and lists showed ID numbers instead of names. The open defect is the steward permission described in Section 7.3. All cases and defects are in `docs/test_results.md`.

### 7.2 Deployment

The system starts with Docker Compose on a computer that has only Docker installed. Table 7.2 describes the two services.

**Table 7.2: Docker Services**

| Service | Image | Task |
| --- | --- | --- |
| `db` | `mysql:8.4` | Runs the scripts in `db` on the first start, keeps data in a volume |
| `web` | `python:3.12-slim` | Runs Flask with Gunicorn on port 5000, with fixed versions |

The web service waits until the database is ready. The health check logs in as `rlms_public` and reads a table, so it succeeds only after every script has finished. The following steps rebuild the system:

1. Copy `docker/.env.example` to `docker/.env` and fill in the values.
2. Run `docker compose -f docker/docker-compose.yml up --build`.
3. Create the first administrator with `docker compose -f docker/docker-compose.yml exec web flask create-user NAME admin`.
4. Open `http://localhost:5000/login`.

The first start also loads the demonstration data. Its five accounts, such as `steward` and `manager_cobalt`, use the password that was given to the data generator, so the administrator created in step 3 needs a different name from `admin`.

The command `docker compose -f docker/docker-compose.yml down -v` deletes the database, and the next start builds it again from the scripts. The setup was tested on Windows with MySQL 8.4.13. All scripts ran without errors, and the 29 permission checks passed.

### 7.3 Limitations and Future Work

Testing and use of the system showed the following limits:

- **Finalization:** The steward account may change `race.status`, so it could finalize a race without the procedure. The website never does this. A procedure that only marks a race as completed would close the gap.
- **Team isolation:** MySQL has no row-level security, so the application restricts a manager to one team.
- **Corrections:** A penalty cannot be withdrawn on the website, and a finalized race cannot be reopened. A league with appeals would need both.
- **Audit log:** Changes to seasons, tracks, teams, drivers and races are not recorded.
- **Reports:** The daily, monthly and annual expenses and the teammate comparison exist as views but have no page on the website.
- **Connection:** The website uses HTTP and is meant for one computer. HTTPS and secure cookies are needed before it is used on a network.
- **Evaluation:** The pain points of the users come from the requirements and the tested workflows. No stewards or administrators of a real league were interviewed.

Future versions could add appeals, import laps and results from a file, and send a notice when a ban or a cost-cap breach occurs.

### 7.4 Team Contributions

Tam and Khanh design the schema and views. Duc and Nhan build the procedures, triggers and web application on that design. Khanh and Tam also prepare the data, tune the queries, test the system, write the report and slides, and give the live demo. Table 7.3 shows the role and responsibilities of each member.

**Table 7.3: Team Responsibilities**

| Team Member | Role | Responsibilities |
| --- | --- | --- |
| Le Huy Tam | Database design, testing and slides | ERD, DDL and normalization to 3NF; test plan and execution, slides, live demo and half of the report |
| Nguyen Hong Khanh | Data, performance and report | Views and reports, seed data and large synthetic dataset, query tuning and load testing, live demo and half of the report |
| Nguyen Trong Nhan | Back end and security | Proposal and requirements, Flask back end, authentication, MySQL roles and grants and Docker deployment |
| Nguyen The Minh Duc | Procedures, triggers and front end | Procedures and triggers for contracts, penalties, bans, finalization, locking, calendar, cost cap and audit log; web interface and dashboards |

### 7.5 Project Timeline

Figure 7.1 shows the schedule from December 13, 2026 to January 15, 2027, in Vietnam time. Black bars mark working periods, and open diamonds mark milestones. The instructor has not yet fixed the date of the class presentation, so the outlined bar marks the expected window of January 11 to 15. The column marked ⋯ stands for the days without scheduled work.

```mermaid
%%{init: {'gantt': {'leftPadding': 170, 'rightPadding': 200}}}%%
gantt
    title RLMS Project Schedule, December 2026 to January 2027
    dateFormat YYYY-MM-DD
    inclusiveEndDates
    axisFormat %d
    tickInterval 1day
    todayMarker off
    %% Bars: start date, end date (the end date is included).
    %% Milestones: date, 1d.

    section Planning
    Team registration and topic :milestone, 2026-12-13, 1d
    Requirements and peer review :2026-12-14, 2026-12-21
    Peer review due :milestone, 2026-12-18, 1d

    section Design and implementation
    1. Database design :2026-12-21, 2026-12-22
    2. Implementation :2026-12-22, 2026-12-24
    3. Verification and validation :2026-12-24, 2026-12-25
    4. Performance testing :2026-12-24, 2026-12-25
    Design PDF due and code freeze :milestone, 2026-12-25, 1d

    section Presentation
    5. Demo preparation and rehearsals :2026-12-26, 2027-01-01
    Report and slides complete :milestone, 2027-01-01, 1d
    Final submission :milestone, 2027-01-01, 1d
    Class presentation (date not fixed) :crit, 2027-01-11, 2027-01-15
```

**Figure 7.1: RLMS Project Schedule for Activities 1 to 5**

The schedule depends on several handovers between members:

- **December 21 to 24:** Tam defines the schema while Nhan prepares the Flask application structure. Once column names and data types are agreed, Khanh loads sample data and Duc connects the web pages to the Flask routes.
- **December 24 to 25:** Khanh generates the large test dataset and compares `EXPLAIN` plans while Tam checks the dashboards against query results. The team fixes defects before the code freeze and submits the design document on December 25.
- **December 26 to January 1:** The team completes the report and slides, prepares the demo script and rehearses the demo. The final submission follows on January 1, 2027. The class presentation is expected between January 11 and 15, 2027, once the instructor fixes the date.

## References

1. Edgar F. Codd. A relational model of data for large shared data banks. *Communications of the ACM*, 13(6):377-387, 1970.
2. Fédération Internationale de l'Automobile. Cost cap administration. <https://www.fia.com/node/43973>.
3. Formula 1. The beginner's guide to F1 penalties. [formula1.com](https://www.formula1.com/en/latest/article/the-beginners-guide-to-f1-penalties.5lne3FfE8IXpGOagsmfq90).
4. Oracle Corporation. *MySQL 8.4 Reference Manual*. <https://dev.mysql.com/doc/refman/8.4/en/>.
5. Niels Provos and David Mazières. A future-adaptable password scheme. *Proceedings of the USENIX Annual Technical Conference*, 1999.
6. Abraham Silberschatz, Henry F. Korth, and S. Sudarshan. *Database System Concepts*. McGraw-Hill, 7 edition, 2019.
