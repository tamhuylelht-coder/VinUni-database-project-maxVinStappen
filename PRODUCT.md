# Racing League Management System

<!-- impeccable:product-schema 1 -->

## Platform

web

## Product purpose

RLMS manages an F1-inspired championship. One race decision can affect the order, points, a future ban and season standings. MySQL applies these rules consistently across the website and database clients. All league data is fictional.

## Users, pain points and use cases

These pain points follow from the role specifications and current workflows. They are design hypotheses, not interview findings.

| User | Pain point | Use case and success condition |
| --- | --- | --- |
| Public viewer | Provisional finishes can look official. Deductions make team totals hard to explain. | Pick a season, compare drivers and teams, then open a round to check classification, fastest laps and public decisions. Only finalized races count toward the championship. |
| Steward | A correction can overwrite a prior result. A decision can trigger a ban. Finalization is irreversible. | Open Race control, pick the round that needs work, enter or correct results, review the provisional order, record a penalty and confirm the lock. See any resulting ban and check cost-cap breaches across teams. |
| Administrator | Numeric references and similar records make it easy to edit or delete the wrong entry. Changes can be difficult to trace. | Locate a record across eight entity types, verify its identity, make a permitted change and inspect the read-only history for audited records by table and action. |
| Team manager | Spending exclusions obscure cap exposure. Contracts and lap history are sensitive. | Check eligible costs and deductions for one season, inspect expenses and contracts and compare laps and stops for the signed-in team only. |

## Working with entities, not tables

Stewards and administrators think about a race, a driver or a team. The first version gave them the database tables instead. This section records what was wrong and the features that fix it.

### Steward

| Pain point | Feature |
| --- | --- |
| After signing in, nothing says which race needs work. | **Race control** lists unfinished rounds with the next action of each. It also shows drivers close to a ban, coming bans and cost-cap breaches. |
| Results, penalties and finalization are separate pages without an order. | **Race workspace.** One race has three numbered steps: Results, Penalties, Review and finalize. Each step shows its progress. |
| The driver and the team are picked by hand for every result. | **Entry list.** The drivers under contract on race day are listed with their team. Saving one opens the next driver without a result. |
| Race times are typed and read in milliseconds. | **Race times** are written as `1:12:58.489` everywhere. Milliseconds are still accepted. |
| The ban rule depends on points that the page does not show. | **Ban warning.** The active points of each driver are visible. The form says when a penalty leads to a ban and asks for confirmation. |
| Finalization is permanent, but the order is on another page. | **Review before locking.** Missing results, the number of penalties and the provisional order are next to the button. |

### Administrator

| Pain point | Feature |
| --- | --- |
| Contracts, expenses and races show numbers such as "Driver ID 3". | **Names everywhere.** Lists show names, and each name opens its record. |
| One question about a driver or team needs several tables. | **Record pages.** A driver page has the team, contracts, results and penalties. A team page has the line-up, budget and managers. Seasons, tracks and races have pages too. |
| A new contract or expense starts from an empty form. | **Add in context.** "Add contract" on a driver page already knows the driver, and saving returns to that page. |
| The type of a record must be known before it can be found. | **One search** covers drivers, teams, tracks, seasons and users. |
| Gaps are noticed only when something fails. | **Overview** lists what needs attention: incomplete line-ups, drivers without a contract, contracts that end soon, teams over the cap and a missing season. |
| A delete button sits beside every row, and a refusal gives no reason. | **Safe delete.** Delete is on the record itself. If other records use it, the page says which ones. |
| The audit log shows user numbers and raw JSON. | **Readable history.** Each entry names the user and the record, and shows the old and new value of each changed field. |

### Everyone

| Pain point | Feature |
| --- | --- |
| The race in progress is at the bottom of the calendar. | **Latest race first.** The calendar starts with the most recent round. The column headers still sort it the other way. |
| A list of 20 drivers does not fit on one screen. | **Compact lists.** Each driver is one line, so the whole field and the form are visible together. Empty sections take one line. |
| A rejected form comes back empty. | The entered values stay in the form, next to the reason. |
| Many rejections only say "The database rejected this change." | Common causes have a clear message, such as a name that is already used. |

The colors, fonts and motion of the first design are unchanged. Sizes and spacing are smaller. The features add no decoration.

## Operating context and constraints

The Flask application serves local Jinja, Bootstrap and Chart.js assets. Public data is available without signing in. Privileged actions require a session and role checks. Preserve CSRF protection, per-role database accounts, prepared statements, team isolation and the audit trail. Only final decisions are public. Marketing and driver salaries are excluded from eligible spending.

## Product principles

- Organize work around races, drivers and teams. Use a table for comparing, not as the starting point.
- Keep the selected season and race status clear at the point of action.
- Explain the consequences of decisions before the user commits them.
- Use the database's standings, deductions and access rules.
- Keep the public championship distinct from private team operations.

## Accessibility and inclusion

Support mobile and desktop use, keyboards, visible focus, readable contrast, text equivalents for charts and reduced motion.

## Evidence on hand

See `docs/markdown/design-document.md` section 2.1, `docs/markdown/final-report.md` section 5.3, `app/routes/`, `db/08_roles.sh` and `db/06_seed.sql`. The demo has three seasons and includes a completed race awaiting finalization.
