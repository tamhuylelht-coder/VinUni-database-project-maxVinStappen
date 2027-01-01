# Tests of the website redesign

All tests run while finishing the test branch, redesigning the steward and administrator pages, tightening the layout, replacing the car and reversing the calendar. Final run: January 1, 2027, MySQL 8.4.13 in Docker on Windows, demo data.

| Suite | Command | Result | Changes data |
| --- | --- | --- | --- |
| [League rules](#league-rules) | `python -m pytest db/tests` | 30 passed | own temporary server |
| [Web tests](#web-tests) | `python -m pytest tests/tam` | 89 passed | no |
| [MySQL accounts](#mysql-accounts) | `docker compose -f docker/docker-compose.yml exec web python tests/nhan/check_roles.py` | 29 passed | no |
| [Browser workflow](#browser-workflow) | `python tests/duc/check_web.py` | 10 groups passed | own temporary server |
| League rules, second check | `python tests/duc/check_sql.py` | 45 passed | own temporary server |
| [Layout](#layout) | `python tests/duc/check_responsive.py` | 22 page checks passed | no |
| [Live demo](#live-demo) | `python tests/khanh/check_web.py` | 24 passed | yes, resets the demo data |

Set `DEMO_PASSWORD` for the web and layout tests. Set `RLMS_URL` if the site is not on port 5000.

The first four suites can run at the same time. Run the live demo alone, because it changes the demo data until its reset.

## League rules

| # | Case | Checks |
| --- | --- | --- |
| T1 | overlapping contract of one driver is rejected | 1 |
| T2 | third race driver in a team is rejected | 1 |
| T3 | reserve driver in a full team is accepted | 1 |
| T4 | repeated round, track or date is rejected | 3 |
| T5 | 12 penalty points ban the driver from the next race | 1 |
| T6 | result of a banned driver is rejected | 1 |
| T7 | finalizing a scheduled race is rejected | 1 |
| T8 | time penalty changes the finishing order | 1 |
| T9 | finalized results and penalties cannot change | 4 |
| T10 | standings count only finalized races | 1 |
| T11 | cost cap deducts 0, 10 or 25 points | 3 |
| T12 | expense changes are audited | 1 |
| T13 | audit log cannot change | 2 |
| T14 | served ban clears the points | 1 |
| T15 | points expire after 12 months | 1 |
| T16 | disqualified and unfinished drivers get no position | 1 |
| T17 | marketing and salaries do not count against the cap | 1 |
| T18 | constructor standings subtract the deduction | 1 |
| T19 | changes to results, penalties, contracts and users are audited | 4 |

## Web tests

| File | Case | Checks |
| --- | --- | --- |
| `test_login.py` | wrong password or unknown user gets one message | 5 |
| `test_login.py` | correct password opens the first page of the role | 4 |
| `test_role_access.py` | each role is refused on the pages of other roles | 44 |
| `test_role_access.py` | visitor is refused on private pages | 11 |
| `test_manager_isolation.py` | another team ID in the address is ignored | 3 |
| `test_manager_isolation.py` | manager cannot open records by ID | 3 |
| `test_csrf.py` | form without a token is refused | 4 |
| `test_csrf.py` | login without a token is refused | 1 |
| `test_csrf.py` | form with a wrong token is refused | 1 |
| `test_workspace.py` | retired driver is listed after the winner | 1 |
| `test_workspace.py` | race control links to the open rounds | 1 |
| `test_workspace.py` | entry list selects the team of the driver | 1 |
| `test_workspace.py` | wrong race time is refused and kept in the form | 3 |
| `test_workspace.py` | rejected contract keeps its values | 1 |
| `test_workspace.py` | duplicate name is explained | 1 |
| `test_workspace.py` | driver who is still used cannot be deleted | 1 |
| `test_workspace.py` | return address stays inside administration | 4 |

## MySQL accounts

| Account | Allowed | Refused |
| --- | --- | --- |
| `rlms_auth` | read password hashes for the login | read contracts, change a role |
| `rlms_public` | read standings and final penalties | read users, penalties, expenses and race entries, change a race |
| `rlms_steward` | read penalties, race entries and active points | read contracts, expenses and users, insert a penalty directly, set a final position, schedule a race |
| `rlms_manager` | read expenses | read users and the audit log, change an expense, finalize a race |
| `rlms_admin` | read the audit log | change or delete audit rows, finalize a race, record a penalty |

## Browser workflow

1. Standings match the database. Both charts, the season filter, search and sorting work.
2. Visitors do not see provisional decisions. Private pages return 403, a missing token returns 400.
3. Two points on top of 10 ban a driver. The banned driver is refused, a wrong time stays in the form and another result is saved.
4. Finalizing hides the forms and publishes the decisions.
5. Two managers see only their own team. The cap chart matches the database.
6. Deleting a driver who is still used is refused with the reason.
7. Overlapping contracts and duplicate rounds show the exact MySQL message.
8. All eight administration lists and forms open. Adding, editing and deleting work, and text is escaped.
9. Audit filters show only the matching changes.
10. Navigation and width are correct at 390 px. There are no JavaScript errors or external requests.

## Layout

Each page is opened at 320, 390, 768, 844, 1024 and 1440 px. It must not scroll sideways, charts need valid values and forms need a CSRF token.

| Role | Pages |
| --- | --- |
| Visitor | standings, calendar, race 28, login |
| Steward | race control, calendar, race 29, results of races 29 and 30, penalties of race 29, cost cap |
| Manager | team overview |
| Administrator | overview, drivers, one driver, one team, one season, search, audit log, expenses, new user, new contract |

## Live demo

| Role | Checks |
| --- | --- |
| Visitor | four public pages open, three private pages are refused |
| Visitor | calendar lists the latest race first |
| Visitor | car drawing contains no text or external image |
| Login | one message for a wrong password and an unknown user, form without a token is refused, cookie is `HttpOnly` and `SameSite=Lax` |
| Steward | lands on race control, sees the cost cap, a penalty bans a driver from round 10, the banned result is refused, race 29 is finalized, the audit log names the user and the account |
| Manager | lands on the overview, another team ID is ignored, administration is refused |
| Administrator | lands on the overview, reads the audit log |
| Reset | every table returns to its starting data |

## Checked by eye

- Screenshots at 1280 and 390 px before and after the layout change: row height, spacing, alignment, clipped tabs and wrapped buttons.
- Standings at 1440 px with the new car, and the calendar at 1280 px.
- Pages of the final report for cut tables, empty pages and old figures.

## Failures found on the way

| Found by | Problem | State |
| --- | --- | --- |
| reading a race page | retired driver listed above the winner | fixed, `test_workspace.py` |
| `tests/khanh/check_web.py` | audit log returned error 500 once it had entries | fixed |
| opening a finalized race | results step returned error 500 | fixed |
| `tests/duc/check_web.py` | search missing on standings with fewer than 10 rows | fixed |

## Not run

These need the `rlms-db` or `rlms-perf` container, or test parts that did not change: `check_seed.py`, `check_reset.py`, `check_audit.py`, `check_big.py`, `check_tuning.py` in this folder.
