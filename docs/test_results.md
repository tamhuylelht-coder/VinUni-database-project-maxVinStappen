# Test results

Run by Tam on Windows 11 with Docker Desktop and MySQL 8.4.

## Summary

| Folder location | What it tests | Result |
|---|---|---|
| `db/tests/` | League rules in the database, T1-T13 | 21 passed |
| `tests/tam/` | Login, role access, manager isolation, CSRF | 56 passed |
| `tests/nhan/check_roles.py` | Rights of the MySQL accounts | 26 passed, 0 failed |
| `tests/duc/check_sql.py` | Database rules (second, independent check) | 45 passed |
| `tests/khanh/check_seed.py` | Demo data | 0 failing |
| `tests/duc/check_web.py` | Web pages in a browser | 10 check groups passed |
| `tests/khanh/check_web.py` | Live demo steps through the website | 0 failing |
| `tests/khanh/check_audit.py` | Audit log | 0 failing |
| `tests/khanh/check_reset.py` | Demo data reset | 0 failing |
| `tests/khanh/check_big.py` | Large dataset | 0 failing |
| `tests/khanh/check_tuning.py` | Queries use their indexes | 0 failing |

One test case can run several times with different values, so the counts are higher than the number of cases.

## How to run

Run every command in PowerShell from the repository root, with Docker Desktop open. Install the packages once:

```powershell
venv\Scripts\Activate.ps1
pip install -r requirements.txt -r tests/duc/requirements.txt pytest requests
```

### `db/tests/`

Uses its own temporary database with `db/tests/fixture.sql`. The website does not need to run.

```powershell
python -m pytest db/tests -v
```

### `tests/`

**Tam: web tests.** They use the running website with the demo data. `DEMO_PASSWORD` is the password of the demo accounts.

```powershell
docker compose up -d
$env:DEMO_PASSWORD = "your-demo-password"
python -m pytest tests/tam -v
```

**Nhan: MySQL account rights.** Runs inside the web container and changes nothing.

```powershell
docker compose up -d
docker compose exec web python tests/nhan/check_roles.py
```

**Duc: database rules and browser pages.** Each script uses its own temporary database and writes its output to `docs/evidence/duc/`. `check_web.py` also needs Google Chrome.

```powershell
python tests/duc/check_sql.py
python tests/duc/check_web.py
```

**Khanh: demo data, audit log and demo reset.** These use a separate container, `rlms-db`, and reload its data. Create it once, then run the scripts in this order.

```powershell
docker run --name rlms-db -e MYSQL_ROOT_PASSWORD=devpass -d mysql:8.4
Start-Sleep 30
python tests/khanh/check_seed.py
python tests/khanh/check_audit.py
python tests/khanh/check_reset.py
```

**Khanh: large dataset and indexes.** These use a second container, `rlms-perf`.

```powershell
docker run --name rlms-perf -e MYSQL_ROOT_PASSWORD=devpass -p 127.0.0.1:3307:3306 -d mysql:8.4
Start-Sleep 30
python db/perf/big_generate.py
python tests/khanh/check_big.py
python tests/khanh/check_tuning.py
```

**Khanh: live demo through the website.** This **resets the data of the running website** to `db/06_seed.sql`, including the passwords of the demo accounts.

```powershell
docker compose up -d
python tests/khanh/check_web.py
```

## Database cases

| Case | Check | Expected | Actual | Owner | Defect |
|---|---|---|---|---|---|
| T1 | Overlapping contract for one driver | Rejected | Rejected | Duc | None |
| T2 | Third race driver in one team | Rejected | Rejected | Duc | None |
| T3 | Reserve driver in a full team | Accepted | Accepted | Duc | None |
| T4 | Repeated round, track or date in a season | Rejected | Rejected | Duc | None |
| T5 | 12 penalty points | Ban for the next race | Ban for race 2 | Duc | None |
| T6 | Result for a banned driver | Rejected | Rejected | Duc | None |
| T7 | Finalize a scheduled race | Rejected | Rejected | Duc | None |
| T8 | Finalize with a time penalty | Order follows adjusted time | Driver 2 first, driver 1 second | Khanh, Duc | None |
| T9 | Change a finalized result or penalty | Rejected | Rejected | Duc | None |
| T10 | Standings before and after finalization | Only finalized races count | Empty before; 25 and 18 points after | Khanh | None |
| T11 | Spending at the cap, 5% over, above 5% | 0, 10, 25 points deducted | 0, 10, 25 | Khanh | None |
| T12 | Insert, update and delete an expense | Three audit rows | Three audit rows | Duc | None |
| T13 | Update or delete the audit log | Rejected | Rejected | Duc | None |

## Web and permission cases

| Case | Check | Expected | Actual | Owner | Defect |
|---|---|---|---|---|---|
| W1 | Wrong password or unknown user | Refused with the same message | Refused | Nhan | None |
| W2 | Correct password for each of the four roles | Opens the page of the role | As expected | Nhan | None |
| W3 | Pages of other roles, and private pages without sign-in | Refused (403) | Refused (403) | Nhan | None |
| W4 | Manager changes the address or an ID to see another team | Own team only, or refused | As expected | Nhan, Duc | None |
| W5 | Form with a missing or wrong CSRF token | Refused (400) | Refused (400) | Nhan | None |
| W6 | Each MySQL account runs a query outside its grants | Refused | Refused | Nhan | None |

W6 is checked by `tests/nhan/check_roles.py`.

## Defects

The tests above found no defects.

## Not tested

- Penalty points cleared after a served ban, and points expiring after 12 months (Added T14-T15 in 'db/tests/test_rules.py')
- Disqualified drivers and drivers who did not finish (Added T16 in 'db/tests/test_rules.py')
- Marketing and driver salaries left out of the cost cap (Added T17 in 'db/tests/test_rules.py')
- Constructor standings and their deductions (Added T18 in 'db/tests/test_rules.py')
- Audit rows for tables other than `expense` (Added T19 in 'db/tests/test_rules.py')

`tests/duc/check_sql.py` covers some of these.

## Gaps found by code review

These are missing features or known limits, not failed tests.

| Gap | Owner | Fixed |
|---|---|---|
| The daily, monthly and annual expense views are not shown on the website | Duc, Khanh | No |
| Record lists are searched and sorted in the browser, not with SQL | Duc | No |
| The steward account can set a race to finalized without `sp_finalize_race` | Nhan | No |

## Evidence

Screenshots are saved in `docs/evidence/tam/`.
