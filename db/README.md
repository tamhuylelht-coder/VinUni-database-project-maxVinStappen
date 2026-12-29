# db/

MySQL 8.4 scripts. Run in number order on an empty database.

| File | Task |
|---|---|
| `01_schema.sql` | D12 |
| `02_indexes.sql` | D12 |
| `03_views.sql` | D22 |
| `04_routines.sql` | D23 |
| `05_triggers.sql` | D23 |
| `06_seed.sql` | D21 |
| `07_audit.sql` | D24 |
| `08_roles.sh` | D33 |

Keys and passwords come from environment variables, never from these files.
