# RLMS - Racing League Management System

**Database Design Document**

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

College of Engineering and Computer Science, VinUniversity, December 25, 2026

## 1 Motivation & Problem Definition

### 1.1 Motivation

Racing leagues are well-known for having rules that are highly dependent on each other. For example, a penalty issued after a race changes the finishing order, the new order changes the championship points, and repeated penalties lead to a race ban [3]. Team spending is also limited by a cost cap [2]. Thus, when these rules are applied by hand, for example in spreadsheets, one correction can require changes in several places, and it is difficult to track who made them.

Considering this pain point, it is clear that the domain is well suited to a relational database. Evidently, contracts must not overlap in time, race classifications must stay consistent with penalties, and results must stop changing after the stewards confirm them. Financial data must also be visible only to the team that owns it. Normal academic or student-level projects, however, often handle such rules in application code, limiting the database only for storage.

The motivation of this project is therefore twofold. First, RLMS aims to show that a database can enforce the rules of a league itself, through constraints, views, procedures, triggers and roles. Second, the project aims to provide a system that others can rebuild and inspect. 

All data are generated and do not describe any real team or driver.

### 1.2 Problem Definition

The problem addressed by this project is the lack of a small and reproducible league management system in which the database, and not the user, keeps the rules consistent. Five specific problems arise:

- **Changing results:** Positions must reflect the latest penalties, and they must stop changing once a race is finalized.
- **Overlapping contracts:** A driver cannot have two contracts at the same time. A `CHECK` constraint sees only one row and cannot detect the conflict.
- **Penalty points and bans:** Points expire after 12 months, and a driver who reaches 12 active points must miss the next race.
- **Sensitive data:** Contracts and expenses must be visible only to certain roles, and every change must be traceable to a user.
- **Disconnected finances:** Expenses should influence the championship through a season cost cap.

The goal is to design a relational database and a web interface that solve these problems together. The database is responsible for correctness and consistency, while the application only handles login, forms and charts.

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
- Search, filter and sort these records through parameterized SQL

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

#### 2.1.3 User Roles and Access

Different users need different parts of the data. RLMS therefore defines four roles, and each role receives only the access it needs. Table 2.1 summarizes this access. Team managers see only the rows of their own team.

**Table 2.1: Access to League Data by Role**

| Data | Public | Steward | Team Manager | Admin |
| --- | --- | --- | --- | --- |
| Results, standings, calendar | Yes | Yes | Yes | Yes |
| Public performance statistics | Yes | Yes | Yes | Yes |
| Laps and pit stops | No | All teams | Own team | Yes |
| Penalties and bans | Final only | Create until finalized | View own team | Yes |
| Contracts and expenses | No | No | Own team | Yes |
| Cost-cap status | No | View all teams | Own team | Yes |
| Users, roles, audit log | No | No | No | Yes |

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

Normalization removes repeated facts, so that each fact is stored in one place and cannot contradict itself [1]. Table 2.2 summarizes how the RLMS schema meets the first three normal forms. The sections after it explain each form and the one deliberate exception.

**Table 2.2: Normalization Analysis of the RLMS Database Schema**

| Normal Form | Details |
| --- | --- |
| **1NF** | • **Single values:** Each column stores one value (e.g., `lap_time_ms = 81250`).<br>• **No repeating groups:** Laps are rows in `lap`, not a list in `race_result`.<br>• **Primary keys:** Every table has one (e.g., `race_id`, `driver_id` and `lap_no` in `lap`). |
| **2NF** | • **1NF satisfied:** All 14 tables meet First Normal Form.<br>• **No partial dependency:** A race time depends on both the race and the driver, while the name of the driver depends on the driver alone and stays in `driver`. |
| **3NF** | • **No transitive dependency:** Points depend on a position, so they are kept in `points_scheme` and not in `race_result`.<br>• **One exception:** `driver_ban.status` can be derived from `served_on`. A `CHECK` constraint keeps the two consistent. |

#### 2.3.1 First Normal Form (1NF)

A table is in First Normal Form when every column holds a single value and a key identifies every row. All 14 tables have a primary key and contain no lists or repeated columns.

The `audit_log` table needs a short explanation, because `old_values` and `new_values` contain JSON. Each value is a copy of a changed row. It is written once, read as a whole and never searched by its contents, so the design treats it as a single value.

#### 2.3.2 Second Normal Form (2NF)

A table is in Second Normal Form when it is in 1NF and no non-key column depends on only part of a composite key. Eleven tables have only single-column candidate keys and therefore satisfy this rule directly. The other three tables were checked individually:

- **race_result:** Every value describes one driver in one race, so it depends on both `race_id` and `driver_id`. The team belongs here because it can differ between races.
- **lap:** The lap time and pit-stop time depend on the race, the driver and the lap number together.
- **race:** The round number, track and date each identify a race within a season. The only column outside these keys is `status`, which depends on the whole race.

#### 2.3.3 Third Normal Form (3NF)

A table is in Third Normal Form when it is in 2NF and no non-key column depends on another non-key column [6]. Storing points in `race_result` would break this rule through the following chain:

> (`race_id`, `driver_id`) → `final_pos` → `points`

The points value depends on the position and is therefore read from `points_scheme`. Table 2.3 lists the candidate keys of every table and the columns that each key determines.

**Table 2.3: Candidate Keys and Functional Dependencies**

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

Table 2.4 summarizes the SQL constructs that turn the ERD into a MySQL schema. The database statements set one character encoding for all text, and strict SQL mode rejects invalid values instead of adjusting them silently. All tables use InnoDB, which provides transactions and foreign-key checks [4].

**Table 2.4: SQL Constructs Used in the RLMS Database Schema (\* implementation milestone)**

| Category | Statements Used | Details |
| --- | --- | --- |
| Database | `CREATE DATABASE`, `USE` | Creates the `rlms` database with `utf8mb4` encoding; strict SQL mode is set in the server configuration |
| Tables | `CREATE TABLE` | 14 tables that use the InnoDB engine |
| Constraints | `FOREIGN KEY`, `UNIQUE`, `CHECK`, `NOT NULL`, `ENUM` | 18 foreign keys, 10 unique keys and 21 `CHECK` constraints |
| Indexes | `CREATE INDEX` | Three composite indexes for laps, penalties and expenses |
| Partitions | `PARTITION BY RANGE` | A partitioned copy of the `lap` table for performance tests |
| Views | `CREATE VIEW` | Five views for results and league rules, and six views for reports |
| Procedures\* | `CREATE PROCEDURE` | Recording a penalty, finalizing a race and scheduling a race |
| Triggers\* | `CREATE TRIGGER` | Contract rules, banned drivers, locks on finalized races and audit logging |
| Roles and grants\* | `CREATE ROLE`, `CREATE USER`, `GRANT` | One account per role, with access to views and procedures only |

The complete scripts for all tables are given in Appendix A. The scripts for indexes, partitions and views are given in Appendix B. The scripts were run in order on an empty MySQL 8.4 server without errors, and all resulting columns match the ERD.

The constructs marked with an asterisk belong to the implementation milestone. They are listed here because the table design already prepares for them. For example, `race.status` allows a trigger to recognize a finalized race, and `audit_log` is ready to receive rows from audit triggers.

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

A `CHECK` constraint can examine only one row. Rules that compare several rows, such as overlapping contracts or the limit of two race drivers, will therefore be enforced by triggers.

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

## 4 Performance Tuning

Most queries in RLMS read a small part of a large table, such as the laps of one driver. This chapter describes how partitions and indexes limit the number of rows that MySQL must read. The effect will be measured in Activity 4.

### 4.1 Database Partitioning Strategy

The `lap` table is expected to be the largest table, with about 720,000 rows in the planned test dataset. MySQL does not support foreign keys on partitioned InnoDB tables [4]. Partitioning `lap` directly would therefore remove its referential integrity. RLMS keeps the original table unpartitioned and evaluates partitioning on a copy:

- **Implementation:** The copy `lap_part` has no foreign keys and is partitioned by `race_id`.
- **Structure:** Five partitions hold about 120 of the 600 generated races each.
- **Query behavior:** A query for one race reads only the partition that contains it. This was confirmed with `EXPLAIN` on the empty table.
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

## 5 Task Division and Plan

The project is divided into sections with one main owner. Each member implements, documents and presents their own part, and another member reviews each deliverable. This chapter lists the responsibilities of each member, the deliverables of Activities 1 to 5 and the schedule.

### 5.1 Team Responsibilities

Table 5.1 shows the role and responsibilities of each member. Everyone also contributes to testing and documentation.

**Table 5.1: Team Responsibilities**

| Team Member | Role | Responsibilities |
| --- | --- | --- |
| Le Huy Tam | Database design lead | ERD, DDL and normalization to 3NF; contract rules, penalties, bans, race finalization and result locking |
| Nguyen Hong Khanh | Database programming | Views and reports, seed data, calendar validation, cost cap, audit log and query tuning |
| Nguyen Trong Nhan | Back end and security | Proposal and requirements, Flask back end, authentication, MySQL roles and grants, Docker deployment and large test dataset |
| Nguyen The Minh Duc | Front end, testing and documentation | Web interface and dashboards, test plan and execution, integration of the report and slides, and live demo |

### 5.2 Deliverables by Activity

Each activity of the project ends with a defined deliverable:

- **Activity 1, conceptual and logical design:** One PDF with the requirements, ERD, normalization to 3NF, DDL, views, indexes, partitioning strategy, sample data notes and project plan.
- **Activity 2, physical implementation:** A MySQL database with sample data, reporting views, procedures for penalties and race finalization, audit triggers and role permissions, connected to the Flask application.
- **Activity 3, verification and validation:** Test results for constraints, permissions and web workflows, including a check that only finalized races count toward the championship.
- **Activity 4, performance testing:** Query plans and timings before and after indexing on the same lap data, and a test of the partitioned copy.
- **Activity 5, final presentation:** The report, the slides and a rehearsed demo of 10 to 15 minutes, followed by questions.

### 5.3 Project Timeline

Figure 5.1 shows the schedule from December 13 to December 28, 2026, in Vietnam time. Black bars mark working periods, and open diamonds mark milestones.

```mermaid
%%{init: {'gantt': {'leftPadding': 170, 'rightPadding': 200}}}%%
gantt
    title RLMS Project Schedule, December 2026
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
    5. Demo preparation and rehearsals :2026-12-26, 2026-12-27
    Report and slides complete :milestone, 2026-12-26, 1d
    Final submission :milestone, 2026-12-27, 1d
    Class presentation and Q&A :milestone, 2026-12-28, 1d
```

**Figure 5.1: RLMS Project Schedule for Activities 1 to 5**

#### Coordination and Deadlines

The schedule depends on several handovers between members:

- **December 21 to 24:** Tam defines the schema while Nhan prepares the Flask application structure. Once column names and data types are agreed, Khanh loads sample data and Duc connects the web pages to the Flask routes.
- **December 24 to 25:** Nhan generates the large test dataset. Khanh compares `EXPLAIN` plans while Duc checks the dashboards against query results. The team fixes defects before the code freeze and submits the design document on December 25.
- **December 26 to 28:** The team completes the report and slides, prepares the demo script and holds the first rehearsal on December 26. The final submission follows on December 27, and the presentation takes place on December 28.

## 6 Sample Data Loading

The database needs realistic data for both demonstration and testing. This chapter gives a preliminary description of how the data will be generated, loaded and checked.

### 6.1 Sample Data Generation

A Python script will generate all data with a fixed random seed, so that every run produces the same records. All names are invented, and each penalty is dated on the day of its race, so that old points expire correctly. Two separate datasets are planned:

- **Demo data:** 3 seasons, 10 tracks, 10 teams, 22 drivers and about 10 races per season. Two seasons are finalized. The current season contains races in every status and one driver with 10 penalty points, so that a ban can be demonstrated.
- **Performance data:** About 720,000 laps, from 25 seasons of 24 races with 20 drivers and about 60 laps each. This dataset is loaded into a separate database and is never mixed with the demo data.

Demo passwords are hashed with bcrypt in Python before they are written to the SQL file.

### 6.2 Load Order and Validation

Foreign keys require parent tables to be loaded first. The load follows this order:

1. `season`, `track`, `team`, `driver` and `points_scheme`
2. `app_user`, `contract`, `race` and `expense`
3. `race_result`, `lap` and `penalty`
4. `driver_ban`

The `audit_log` table is not loaded. Its triggers are installed after the sample data, so that the log starts empty. Large tables are inserted in batches inside transactions.

The following checks are planned after each load:

- **Row counts:** The number of rows in each table matches the output of the generator.
- **Race entries:** Every driver in `lap` and `penalty` has a result in the same race.
- **Teams:** The team in each result matches the contract of the driver on the race date.
- **Calculations:** The standings after one race match a result calculated by hand.
- **Constraints:** Sample rows that break a rule are rejected.

## References

1. Edgar F. Codd. A relational model of data for large shared data banks. *Communications of the ACM*, 13(6):377-387, 1970.
2. Fédération Internationale de l'Automobile. Cost cap administration. <https://www.fia.com/node/43973>.
3. Formula 1. The beginner's guide to F1 penalties. [formula1.com](https://www.formula1.com/en/latest/article/the-beginners-guide-to-f1-penalties.5lne3FfE8IXpGOagsmfq90).
4. Oracle Corporation. *MySQL 8.4 Reference Manual*. <https://dev.mysql.com/doc/refman/8.4/en/>.
5. Niels Provos and David Mazières. A future-adaptable password scheme. *Proceedings of the USENIX Annual Technical Conference*, 1999.
6. Abraham Silberschatz, Henry F. Korth, and S. Sudarshan. *Database System Concepts*. McGraw-Hill, 7 edition, 2019.

## Appendix A: Table Definitions

This appendix contains the complete DDL script for all 14 tables, from the file `db/01_schema.sql`. The script is printed in two columns. Each column is read from top to bottom, and the statements appear in the order in which they run.

### A.1 Seasons, Tracks, Teams and Drivers

**Database**

```sql
CREATE DATABASE rlms CHARACTER SET utf8mb4;
USE rlms;
```

**`season`**

```sql
CREATE TABLE season (
  season_id       INT
                  NOT NULL AUTO_INCREMENT,
  year            SMALLINT      NOT NULL,
  start_date      DATE          NOT NULL,
  end_date        DATE          NOT NULL,
  cost_cap_amount DECIMAL(14,2) NOT NULL,
  PRIMARY KEY (season_id),
  CONSTRAINT uq_season_year UNIQUE (year),
  CONSTRAINT ck_season_dates
    CHECK (end_date >= start_date),
  CONSTRAINT ck_season_cap
    CHECK (cost_cap_amount >= 0)
) ENGINE = InnoDB;
```

**`track`**

```sql
CREATE TABLE track (
  track_id  INT          NOT NULL AUTO_INCREMENT,
  name      VARCHAR(32)  NOT NULL,
  country   VARCHAR(32)  NOT NULL,
  length_km DECIMAL(5,3) NOT NULL,
  laps      SMALLINT     NOT NULL,
  PRIMARY KEY (track_id),
  CONSTRAINT uq_track_name UNIQUE (name),
  CONSTRAINT ck_track_length CHECK (length_km > 0),
  CONSTRAINT ck_track_laps CHECK (laps > 0)
) ENGINE = InnoDB;
```

**`team`**

```sql
CREATE TABLE team (
  team_id      INT         NOT NULL AUTO_INCREMENT,
  name         VARCHAR(32) NOT NULL,
  base_country VARCHAR(32) NOT NULL,
  founded_year SMALLINT    NULL,
  PRIMARY KEY (team_id),
  CONSTRAINT uq_team_name UNIQUE (name)
) ENGINE = InnoDB;
```

**`driver`**

```sql
CREATE TABLE driver (
  driver_id     INT         NOT NULL AUTO_INCREMENT,
  name          VARCHAR(32) NOT NULL,
  nationality   VARCHAR(32) NOT NULL,
  date_of_birth DATE        NOT NULL,
  license_no    VARCHAR(32) NOT NULL,
  PRIMARY KEY (driver_id),
  CONSTRAINT uq_driver_license UNIQUE (license_no)
) ENGINE = InnoDB;
```

**`points_scheme`**

```sql
CREATE TABLE points_scheme (
  position SMALLINT NOT NULL,
  points   SMALLINT NOT NULL,
  PRIMARY KEY (position),
  CONSTRAINT ck_scheme_position CHECK (position > 0),
  CONSTRAINT ck_scheme_points CHECK (points >= 0)
) ENGINE = InnoDB;
```

### A.2 Races, Contracts, Results and Laps

**`race`**

```sql
CREATE TABLE race (
  race_id   INT      NOT NULL AUTO_INCREMENT,
  season_id INT      NOT NULL,
  track_id  INT      NOT NULL,
  round_no  SMALLINT NOT NULL,
  race_date DATE     NOT NULL,
  status    ENUM('scheduled','completed','finalized')
            NOT NULL DEFAULT 'scheduled',
  PRIMARY KEY (race_id),
  CONSTRAINT uq_race_round
    UNIQUE (season_id, round_no),
  CONSTRAINT uq_race_track
    UNIQUE (season_id, track_id),
  CONSTRAINT uq_race_date
    UNIQUE (season_id, race_date),
  CONSTRAINT fk_race_season FOREIGN KEY (season_id)
    REFERENCES season (season_id) ON DELETE RESTRICT,
  CONSTRAINT fk_race_track FOREIGN KEY (track_id)
    REFERENCES track (track_id) ON DELETE RESTRICT,
  CONSTRAINT ck_race_round CHECK (round_no > 0)
) ENGINE = InnoDB;
```

**`contract`**

```sql
CREATE TABLE contract (
  contract_id INT           NOT NULL AUTO_INCREMENT,
  driver_id   INT           NOT NULL,
  team_id     INT           NOT NULL,
  role        ENUM('race','reserve') NOT NULL,
  salary      DECIMAL(14,2) NULL,
  start_date  DATE          NOT NULL,
  -- NULL = open-ended contract
  end_date    DATE          NULL,
  PRIMARY KEY (contract_id),
  CONSTRAINT fk_contract_driver
    FOREIGN KEY (driver_id)
    REFERENCES driver (driver_id) ON DELETE RESTRICT,
  CONSTRAINT fk_contract_team FOREIGN KEY (team_id)
    REFERENCES team (team_id) ON DELETE RESTRICT,
  CONSTRAINT ck_contract_dates
    CHECK (end_date IS NULL
      OR end_date >= start_date),
  CONSTRAINT ck_contract_salary CHECK (salary >= 0)
) ENGINE = InnoDB;
```

**`race_result`**

```sql
CREATE TABLE race_result (
  race_id        INT      NOT NULL,
  driver_id      INT      NOT NULL,
  team_id        INT      NOT NULL,
  quali_time_ms  INT      NULL,
  quali_pos      SMALLINT NULL,
  grid_pos       SMALLINT NULL,
  laps_completed SMALLINT NULL,
  total_time_ms  INT      NULL,
  status         ENUM('finished','dnf','dns')
                 NOT NULL,
  -- filled when the race is finalized
  final_pos      SMALLINT NULL,
  PRIMARY KEY (race_id, driver_id),
  CONSTRAINT uq_result_final
    UNIQUE (race_id, final_pos),
  CONSTRAINT fk_result_race FOREIGN KEY (race_id)
    REFERENCES race (race_id) ON DELETE RESTRICT,
  CONSTRAINT fk_result_driver FOREIGN KEY (driver_id)
    REFERENCES driver (driver_id) ON DELETE RESTRICT,
  CONSTRAINT fk_result_team FOREIGN KEY (team_id)
    REFERENCES team (team_id) ON DELETE RESTRICT,
  CONSTRAINT ck_result_times
    CHECK (quali_time_ms >= 0
      AND total_time_ms >= 0),
  CONSTRAINT ck_result_laps
    CHECK (laps_completed >= 0),
  CONSTRAINT ck_result_pos
    CHECK (quali_pos > 0 AND grid_pos > 0
      AND final_pos > 0),
  CONSTRAINT ck_result_finished
    CHECK (status <> 'finished'
      OR (total_time_ms IS NOT NULL
        AND laps_completed IS NOT NULL)),
  CONSTRAINT ck_result_classified
    CHECK (final_pos IS NULL
      OR status = 'finished')
) ENGINE = InnoDB;
```

**`lap`**

```sql
CREATE TABLE lap (
  race_id         INT      NOT NULL,
  driver_id       INT      NOT NULL,
  lap_no          SMALLINT NOT NULL,
  lap_time_ms     INT      NOT NULL,
  -- NULL = no pit stop on this lap
  pit_duration_ms INT      NULL,
  PRIMARY KEY (race_id, driver_id, lap_no),
  CONSTRAINT fk_lap_race FOREIGN KEY (race_id)
    REFERENCES race (race_id) ON DELETE RESTRICT,
  CONSTRAINT fk_lap_driver FOREIGN KEY (driver_id)
    REFERENCES driver (driver_id) ON DELETE RESTRICT,
  CONSTRAINT ck_lap_no CHECK (lap_no > 0),
  CONSTRAINT ck_lap_times
    CHECK (lap_time_ms >= 0 AND pit_duration_ms >= 0)
) ENGINE = InnoDB;
```

### A.3 User Accounts and Audit Log

**`app_user`**

```sql
CREATE TABLE app_user (
  user_id       INT          NOT NULL AUTO_INCREMENT,
  username      VARCHAR(32)  NOT NULL,
  -- bcrypt hash computed in Python
  password_hash VARCHAR(128) NOT NULL,
  role          ENUM('public','steward',
                     'manager','admin') NOT NULL,
  -- set for team managers only
  team_id       INT          NULL,
  created_at    DATETIME
                NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id),
  CONSTRAINT uq_user_username UNIQUE (username),
  CONSTRAINT fk_user_team FOREIGN KEY (team_id)
    REFERENCES team (team_id) ON DELETE RESTRICT,
  CONSTRAINT ck_user_team
    CHECK ((role = 'manager')
      = (team_id IS NOT NULL))
) ENGINE = InnoDB;
```

**`audit_log`**

```sql
CREATE TABLE audit_log (
  log_id      BIGINT       NOT NULL AUTO_INCREMENT,
  -- NULL = change made outside the application
  app_user_id INT          NULL,
  db_account  VARCHAR(128) NOT NULL,
  table_name  VARCHAR(32)  NOT NULL,
  action      VARCHAR(32)  NOT NULL,
  row_pk      VARCHAR(128) NOT NULL,
  old_values  JSON         NULL,
  new_values  JSON         NULL,
  changed_at  DATETIME
              NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (log_id),
  CONSTRAINT fk_audit_user FOREIGN KEY (app_user_id)
    REFERENCES app_user (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;
```

### A.4 Penalties, Bans and Expenses

**`penalty`**

```sql
CREATE TABLE penalty (
  penalty_id     INT
                 NOT NULL AUTO_INCREMENT,
  race_id        INT          NOT NULL,
  driver_id      INT          NOT NULL,
  issued_by      INT          NOT NULL,
  description    VARCHAR(255) NULL,
  time_penalty_s SMALLINT     NOT NULL DEFAULT 0,
  penalty_points TINYINT      NOT NULL DEFAULT 0,
  is_dsq         BOOLEAN      NOT NULL DEFAULT FALSE,
  issued_at      DATETIME
                 NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (penalty_id),
  CONSTRAINT fk_penalty_race FOREIGN KEY (race_id)
    REFERENCES race (race_id) ON DELETE RESTRICT,
  CONSTRAINT fk_penalty_driver
    FOREIGN KEY (driver_id)
    REFERENCES driver (driver_id) ON DELETE RESTRICT,
  CONSTRAINT fk_penalty_user FOREIGN KEY (issued_by)
    REFERENCES app_user (user_id) ON DELETE RESTRICT,
  CONSTRAINT ck_penalty_time
    CHECK (time_penalty_s >= 0),
  CONSTRAINT ck_penalty_points
    CHECK (penalty_points BETWEEN 0 AND 12)
) ENGINE = InnoDB;
```

**`driver_ban`**

```sql
CREATE TABLE driver_ban (
  ban_id         INT      NOT NULL AUTO_INCREMENT,
  penalty_id     INT      NOT NULL,
  banned_race_id INT      NOT NULL,
  status         ENUM('scheduled','served')
                 NOT NULL DEFAULT 'scheduled',
  served_on      DATETIME NULL,
  PRIMARY KEY (ban_id),
  CONSTRAINT uq_ban_penalty UNIQUE (penalty_id),
  CONSTRAINT fk_ban_penalty FOREIGN KEY (penalty_id)
    REFERENCES penalty (penalty_id)
      ON DELETE RESTRICT,
  CONSTRAINT fk_ban_race FOREIGN KEY (banned_race_id)
    REFERENCES race (race_id) ON DELETE RESTRICT,
  CONSTRAINT ck_ban_served
    CHECK ((status = 'served')
      = (served_on IS NOT NULL))
) ENGINE = InnoDB;
```

**`expense`**

```sql
CREATE TABLE expense (
  expense_id   INT           NOT NULL AUTO_INCREMENT,
  team_id      INT           NOT NULL,
  season_id    INT           NOT NULL,
  category     ENUM('staff','aerodynamics',
                 'power_unit','logistics',
                 'marketing','driver_salary')
                 NOT NULL,
  amount       DECIMAL(14,2) NOT NULL,
  expense_date DATE          NOT NULL,
  description  VARCHAR(255)  NULL,
  PRIMARY KEY (expense_id),
  CONSTRAINT fk_expense_team FOREIGN KEY (team_id)
    REFERENCES team (team_id) ON DELETE RESTRICT,
  CONSTRAINT fk_expense_season
    FOREIGN KEY (season_id)
    REFERENCES season (season_id) ON DELETE RESTRICT,
  CONSTRAINT ck_expense_amount CHECK (amount >= 0)
) ENGINE = InnoDB;
```

## Appendix B: Indexes and Views

This appendix contains two scripts. The file `db/02_indexes.sql` creates the indexes and the partitioned table, and `db/03_views.sql` creates the views.

### B.1 Indexes and Partitioned Table

**Composite indexes**

```sql
-- One driver's laps and pit stops across races
CREATE INDEX ix_lap_driver ON lap
  (driver_id, race_id, lap_time_ms, pit_duration_ms);

-- One driver's penalty points in the last 12 months
CREATE INDEX ix_penalty_driver ON penalty
  (driver_id, issued_at, penalty_points);

-- Team spending per season, split by category
CREATE INDEX ix_expense_team ON expense
  (team_id, season_id, category, amount);
```

**`lap_part`**

```sql
-- Experiment only: lap without foreign keys
CREATE TABLE lap_part (
  race_id         INT      NOT NULL,
  driver_id       INT      NOT NULL,
  lap_no          SMALLINT NOT NULL,
  lap_time_ms     INT      NOT NULL,
  pit_duration_ms INT      NULL,
  PRIMARY KEY (race_id, driver_id, lap_no)
) ENGINE = InnoDB
PARTITION BY RANGE (race_id) (
  PARTITION p1 VALUES LESS THAN (121),
  PARTITION p2 VALUES LESS THAN (241),
  PARTITION p3 VALUES LESS THAN (361),
  PARTITION p4 VALUES LESS THAN (481),
  PARTITION p5 VALUES LESS THAN MAXVALUE
);
```

### B.2 Views for Results and League Rules

**`v_race_classification`**

```sql
-- Provisional order and points, after penalties
CREATE VIEW v_race_classification AS
WITH pen AS (
  SELECT race_id, driver_id,
         SUM(time_penalty_s) AS penalty_s,
         MAX(is_dsq) AS is_dsq
  FROM penalty
  GROUP BY race_id, driver_id
), res AS (
  SELECT rr.race_id, rr.driver_id, rr.team_id,
         rr.status, rr.laps_completed, rr.grid_pos,
         rr.total_time_ms
           + COALESCE(pen.penalty_s, 0) * 1000
           AS adjusted_time_ms,
         COALESCE(pen.is_dsq, 0) AS is_dsq,
         (rr.status = 'finished'
           AND COALESCE(pen.is_dsq, 0) = 0)
           AS is_classified
  FROM race_result rr
  LEFT JOIN pen ON pen.race_id = rr.race_id
       AND pen.driver_id = rr.driver_id
), ranked AS (
  SELECT res.*,
         CASE WHEN is_classified THEN
           ROW_NUMBER() OVER (
             PARTITION BY race_id
             ORDER BY is_classified DESC,
                      laps_completed DESC,
                      adjusted_time_ms,
                      grid_pos, driver_id)
         END AS provisional_pos
  FROM res
)
SELECT ranked.race_id, ranked.driver_id,
       ranked.team_id, ranked.status, ranked.is_dsq,
       ranked.laps_completed,
       ranked.adjusted_time_ms,
       ranked.provisional_pos,
       COALESCE(ps.points, 0) AS provisional_points
FROM ranked
LEFT JOIN points_scheme ps
       ON ps.position = ranked.provisional_pos;
```

**`v_driver_standings`**

```sql
-- Championship points, finalized races only
CREATE VIEW v_driver_standings AS
SELECT t.*,
       RANK() OVER (
         PARTITION BY season_id
         ORDER BY total_points DESC, wins DESC)
         AS standing
FROM (
  SELECT r.season_id, rr.driver_id,
         d.name AS driver_name,
         SUM(COALESCE(ps.points, 0)) AS total_points,
         SUM(COALESCE(rr.final_pos = 1, 0)) AS wins
  FROM race_result rr
  JOIN race r ON r.race_id = rr.race_id
       AND r.status = 'finalized'
  JOIN driver d ON d.driver_id = rr.driver_id
  LEFT JOIN points_scheme ps
         ON ps.position = rr.final_pos
  GROUP BY r.season_id, rr.driver_id, d.name
) t;
```

**`v_cost_cap_status`**

```sql
-- Marketing and driver salaries do not count
CREATE VIEW v_cost_cap_status AS
SELECT s.*,
       CASE WHEN spent <= cost_cap_amount
              THEN 'within_cap'
            WHEN spent <= cost_cap_amount * 1.05
              THEN 'minor'
            ELSE 'material' END AS breach,
       CASE WHEN spent <= cost_cap_amount
              THEN 0
            WHEN spent <= cost_cap_amount * 1.05
              THEN 10
            ELSE 25 END AS points_deduction
FROM (
  SELECT se.season_id, t.team_id,
         t.name AS team_name, se.cost_cap_amount,
         COALESCE(SUM(e.amount), 0) AS spent
  FROM season se
  CROSS JOIN team t
  LEFT JOIN expense e
         ON e.season_id = se.season_id
        AND e.team_id = t.team_id
        AND e.category NOT IN
            ('marketing', 'driver_salary')
  GROUP BY se.season_id, t.team_id, t.name,
           se.cost_cap_amount
) s;
```

**`v_constructor_standings`**

```sql
-- Finalized races, minus the cost-cap deduction
CREATE VIEW v_constructor_standings AS
SELECT t.*,
       RANK() OVER (
         PARTITION BY season_id
         ORDER BY total_points DESC, wins DESC)
         AS standing
FROM (
  SELECT r.season_id, rr.team_id, c.team_name,
         SUM(COALESCE(ps.points, 0)) AS race_points,
         c.points_deduction,
         SUM(COALESCE(ps.points, 0))
           - c.points_deduction AS total_points,
         SUM(COALESCE(rr.final_pos = 1, 0)) AS wins
  FROM race_result rr
  JOIN race r ON r.race_id = rr.race_id
       AND r.status = 'finalized'
  JOIN v_cost_cap_status c
       ON c.season_id = r.season_id
       AND c.team_id = rr.team_id
  LEFT JOIN points_scheme ps
         ON ps.position = rr.final_pos
  GROUP BY r.season_id, rr.team_id, c.team_name,
           c.points_deduction
) t;
```

**`v_driver_active_points`**

```sql
-- Last 12 months, after the last served ban
CREATE VIEW v_driver_active_points AS
SELECT d.driver_id, d.name AS driver_name,
       COALESCE(SUM(p.penalty_points), 0)
         AS active_points
FROM driver d
LEFT JOIN (
  SELECT p2.driver_id,
         MAX(b.served_on) AS last_served
  FROM driver_ban b
  JOIN penalty p2 ON p2.penalty_id = b.penalty_id
  WHERE b.status = 'served'
  GROUP BY p2.driver_id
) s ON s.driver_id = d.driver_id
LEFT JOIN penalty p
       ON p.driver_id = d.driver_id
      AND p.issued_at > NOW() - INTERVAL 12 MONTH
      AND (s.last_served IS NULL
           OR p.issued_at > s.last_served)
GROUP BY d.driver_id, d.name;
```

### B.3 Views for Reports

**`v_team_daily_expense`**

```sql
CREATE VIEW v_team_daily_expense AS
SELECT team_id, expense_date,
       SUM(amount) AS total_amount
FROM expense
GROUP BY team_id, expense_date;
```

**`v_team_monthly_expense`**

```sql
CREATE VIEW v_team_monthly_expense AS
SELECT team_id,
       YEAR(expense_date) AS expense_year,
       MONTH(expense_date) AS expense_month,
       SUM(amount) AS total_amount
FROM expense
GROUP BY team_id, YEAR(expense_date),
         MONTH(expense_date);
```

**`v_team_annual_expense`**

```sql
CREATE VIEW v_team_annual_expense AS
SELECT team_id,
       YEAR(expense_date) AS expense_year,
       SUM(amount) AS total_amount
FROM expense
GROUP BY team_id, YEAR(expense_date);
```

**`v_fastest_laps`**

```sql
-- Equal times are all shown
CREATE VIEW v_fastest_laps AS
SELECT race_id, driver_id, lap_no, lap_time_ms
FROM (
  SELECT race_id, driver_id, lap_no, lap_time_ms,
         RANK() OVER (
           PARTITION BY race_id
           ORDER BY lap_time_ms) AS rk
  FROM lap
) x
WHERE rk = 1;
```

**`v_avg_pit_stop_by_team`**

```sql
CREATE VIEW v_avg_pit_stop_by_team AS
SELECT r.season_id, rr.team_id,
       COUNT(*) AS pit_stops,
       AVG(l.pit_duration_ms) AS avg_pit_ms
FROM lap l
JOIN race_result rr
     ON rr.race_id = l.race_id
     AND rr.driver_id = l.driver_id
JOIN race r ON r.race_id = l.race_id
WHERE l.pit_duration_ms IS NOT NULL
GROUP BY r.season_id, rr.team_id;
```

**`v_teammate_comparison`**

```sql
-- One row per pair of teammates in each race
CREATE VIEW v_teammate_comparison AS
SELECT a.race_id, a.team_id,
       a.driver_id AS driver_a,
       b.driver_id AS driver_b,
       a.final_pos AS final_pos_a,
       b.final_pos AS final_pos_b,
       a.quali_time_ms - b.quali_time_ms
         AS quali_gap_ms
FROM race_result a
JOIN race_result b
     ON b.race_id = a.race_id
     AND b.team_id = a.team_id
     AND b.driver_id > a.driver_id
JOIN race r ON r.race_id = a.race_id
     AND r.status = 'finalized';
```
