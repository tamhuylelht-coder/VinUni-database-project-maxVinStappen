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
| Steward | A correction can overwrite a prior result. A decision can trigger a ban. Finalization is irreversible. | Find an unfinished round, enter or correct results, review the provisional order, record a penalty and confirm the lock. See any resulting ban and check cost-cap breaches across teams. |
| Administrator | Numeric references and similar records make it easy to edit or delete the wrong entry. Changes can be difficult to trace. | Locate a record across eight entity types, verify its identity, make a permitted change and inspect the read-only history for audited records by table and action. |
| Team manager | Spending exclusions obscure cap exposure. Contracts and lap history are sensitive. | Check eligible costs and deductions for one season, inspect expenses and contracts and compare laps and stops for the signed-in team only. |

## Operating context and constraints

The Flask application serves local Jinja, Bootstrap and Chart.js assets. Public data is available without signing in. Privileged actions require a session and role checks. Preserve CSRF protection, per-role database accounts, prepared statements, team isolation and the audit trail. Only final decisions are public. Marketing and driver salaries are excluded from eligible spending.

## Product principles

- Keep the selected season and race status clear at the point of action.
- Explain the consequences of decisions before the user commits them.
- Use the database's standings, deductions and access rules.
- Keep the public championship distinct from private team operations.

## Accessibility and inclusion

Support mobile and desktop use, keyboards, visible focus, readable contrast, text equivalents for charts and reduced motion.

## Evidence on hand

See `docs/markdown/design-document.md` section 2.1, `docs/markdown/final-report.md` section 5.3, `app/routes/`, `db/08_roles.sh` and `db/06_seed.sql`. The demo has three seasons and includes a completed race awaiting finalization.
