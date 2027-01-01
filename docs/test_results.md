# Test results

Run on January 1, 2027, with MySQL 8.4.13 in Docker on Windows. The web tests used the demo data.

## Summary

| Suite | Command | Result |
| --- | --- | --- |
| League rules in SQL (T1 to T19) | `python -m pytest db/tests` | 30 passed |
| Login, roles, isolation, CSRF, workspaces | `python -m pytest tests/tam` | 89 passed |
| MySQL accounts | `docker compose -f docker/docker-compose.yml exec web python tests/nhan/check_roles.py` | 29 passed |
| Full workflow in a browser | `python tests/duc/check_web.py` | 10 groups passed |
| Layout at six widths, 320 to 1440 px | `python tests/duc/check_responsive.py` | 22 page checks passed |
| Live demo through the website | `python tests/khanh/check_web.py` | 24 passed |
| League rules, second independent check | `python tests/duc/check_sql.py` | 45 passed |
| Demo data | `python tests/khanh/check_seed.py` | 0 failing |
| Audit log | `python tests/khanh/check_audit.py` | 0 failing |
| Demo data reset | `python tests/khanh/check_reset.py` | 0 failing |
| Large dataset | `python tests/khanh/check_big.py` | 0 failing |
| Queries use their indexes | `python tests/khanh/check_tuning.py` | 0 failing |

`tests/tam` and `check_responsive.py` need the running website and `DEMO_PASSWORD`. Set `RLMS_URL` if the port is not 5000. `tests/khanh/check_web.py` resets the demo data, including the passwords of the demo accounts.

Tam ran the five data checks at the end of the table on Windows 11. They need the separate containers `rlms-db` and `rlms-perf`, see [tests/khanh/](../tests/khanh/README.md). One case can run several times with different values, so the counts are higher than the number of cases.

Install the packages once:

```powershell
pip install -r requirements.txt -r tests/duc/requirements.txt pytest requests
```

## League rules

| # | Case | Expected | Result |
| --- | --- | --- | --- |
| T1 | overlapping contract, same driver | rejected | pass |
| T2 | third race driver in one team | rejected | pass |
| T3 | reserve driver in a full team | accepted | pass |
| T4 | repeated round, track or date in a season | rejected | pass |
| T5 | 12 penalty points | ban for the next race | pass |
| T6 | result for a banned driver | rejected | pass |
| T7 | finalize a scheduled race | rejected | pass |
| T8 | finalize with a time penalty | order follows the adjusted time | pass |
| T9 | change a finalized result or penalty | rejected | pass |
| T10 | standings before and after finalization | only finalized races count | pass |
| T11 | spending at the cap, 5% over, above 5% | 0, 10 and 25 points | pass |
| T12 | insert, update and delete an expense | three audit rows | pass |
| T13 | update or delete the audit log | rejected | pass |
| T14 | finalize the race of a ban | ban served, points cleared | pass |
| T15 | penalty points 13 and 11 months old | only the newer points count | pass |
| T16 | finalize with a disqualified and an unfinished driver | neither gets a position | pass |
| T17 | marketing and driver salary expenses | not counted against the cap | pass |
| T18 | constructor standings of a team 5% over the cap | 10 points subtracted | pass |
| T19 | insert, update and delete a result, penalty, contract and user | three audit rows each | pass |

Every rejected case also checks the exact message.

## Web and permissions

| Case | Expected | Result |
| --- | --- | --- |
| wrong password, unknown user | same message, not signed in | pass |
| correct password | first page of the role | pass |
| each role on the pages of other roles | error 403 | pass |
| another team ID in the address | own team only | pass |
| form without a CSRF token, or with a wrong one | error 400 | pass |
| query outside the grants of a MySQL account | refused by MySQL | pass |
| rejected result or contract form | reason shown, values kept | pass |
| delete a driver who is still used | refused with the reason | pass |
| return address outside the administration pages | ignored | pass |

## Defects

| # | Case | Expected | Actual | Area | State |
| --- | --- | --- | --- | --- | --- |
| D1 | open a race that is not finalized | retired drivers at the end | listed above the winner, because `ORDER BY position` used the column of `points_scheme` | `app/routes/public.py` | fixed, tested |
| D2 | send a form that a rule rejects | values stay in the form | the form came back empty | steward and admin forms | fixed, tested |
| D3 | save a team name that exists | clear reason | "The database rejected this change." | error messages | fixed, tested |
| D4 | read contracts, expenses or races as admin | names | ID numbers only | admin lists | fixed |
| D5 | enter a race time | hours, minutes and seconds | milliseconds only | results form | fixed, tested |
| D6 | run the browser check | tests the real back end | tested a separate copy of it | `tests/duc/preview.py` | fixed |
| D7 | open the audit log with entries, and the results step of a finalized race, after the redesign | page opens | error 500 | admin and steward pages | fixed before release, tested |
| D8 | set a race to finalized with the steward account, without the procedure | refused | allowed by MySQL; the website never does it | `db/08_roles.sh` | open |

## Gaps

Missing features or known limits, not failed tests.

| Gap | State |
| --- | --- |
| The daily, monthly and annual expense views and the teammate comparison have no page | open |
| Lists are filtered and sorted in the browser; only the administrator search uses SQL | open |

## Evidence

Screenshots of the test cases are described in [evidence/tam/README.md](evidence/tam/README.md). Screenshots of the current pages are in [evidence/tam/website/](evidence/tam/website/), and more are in [evidence/duc/](evidence/duc/).

| File in `evidence/tam/website/` | Shows |
| --- | --- |
| `01-race-control.png` | first page of a steward |
| `02-entry-list.png` | result entry for the drivers under contract |
| `03-ban-warning.png` | warning before a penalty that causes a ban |
| `04-review.png` | checks before finalization |
| `05-overview.png` | first page of an administrator |
| `06-driver.png` | record page of a driver |
| `07-rejected-contract.png` | rejected contract that keeps its values |
| `08-manager.png` | overview of one team |
| `09-login-failed.png` | message after a wrong password |
