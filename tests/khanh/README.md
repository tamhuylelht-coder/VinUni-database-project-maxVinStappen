# Khanh's tests

Every test of the website redesign, with its cases and results, is listed in [session-tests.md](session-tests.md).

Run from the repository root. They need Docker and MySQL 8.4 containers.

## Automatic checks

```powershell
pip install bcrypt
python tests/khanh/check_seed.py
```

This **deletes and reloads** the `rlms` database in `rlms-db`. Set `DEMO_PASSWORD` first to also check the password hashes and that `db/06_seed.sql` matches the generator. The last line should be `0 failing`.

## Check one race by hand

1. Get the raw data:
   ```powershell
   Get-Content tests/khanh/race3_inputs.sql | docker exec -i rlms-db mysql -uroot -pdevpass -t rlms
   ```
2. Remove drivers who did not finish or were disqualified. Add `penalty_s x 1000` to `total_time_ms`. Sort by most laps, then lowest adjusted time. Points for the top ten: 25, 18, 15, 12, 10, 8, 6, 4, 2, 1.
3. Compare with the database:
   ```powershell
   Get-Content tests/khanh/race3_answer.sql | docker exec -i rlms-db mysql -uroot -pdevpass -t rlms
   ```

Expected: Hugo Lacombe has a 5 s penalty and finishes 6th, behind Oscar Whitlock.

## Large dataset

Start the second server once, then build, load and check:

```powershell
docker run --name rlms-perf -e MYSQL_ROOT_PASSWORD=devpass -p 127.0.0.1:3307:3306 -d mysql:8.4
python db/perf/big_generate.py
python tests/khanh/check_big.py
```

Wait about 30 seconds after `docker run`. If the container already exists, use `docker start rlms-perf`. The generator deletes and reloads the `rlms` database on that server only.

## Query tuning

```powershell
python tests/khanh/check_tuning.py
python db/perf/tune.py
```

The first checks that each query uses its index. The second measures again and rewrites `db/perf/plans.txt`; times change a little between runs.

## Demo reset

```powershell
python tests/khanh/check_reset.py
```

Rebuilds `rlms-db`, runs the demo steps, resets twice and compares every table with the starting state.

## Audit log

```powershell
python tests/khanh/check_audit.py
```

Tests the audit triggers in `rlms-db`, prints the log row used in report 5.5 and restores the demo data.

## Website and live demo

```powershell
docker compose -f docker/docker-compose.yml up --build -d
python tests/khanh/check_web.py
```

Signs in as each role, runs the demo through the web pages, then **resets the demo data** in the Compose database. It needs `docker/.env` (see `docker/.env.example`).
