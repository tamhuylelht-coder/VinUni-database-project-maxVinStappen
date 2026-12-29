# Demo data tests

Run from the repository root. They need the `rlms-db` container (MySQL 8.4).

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
