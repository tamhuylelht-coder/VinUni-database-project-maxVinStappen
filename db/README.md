# db/

MySQL 8.4 scripts. Run in number order on an empty database.

| File | Content |
|---|---|
| `01_schema.sql` | 14 tables with keys and constraints |
| `02_indexes.sql` | three composite indexes and the partitioned copy of `lap` |
| `03_views.sql` | 11 views for league rules and reports |
| `04_routines.sql` | three stored procedures |
| `05_triggers.sql` | 10 triggers for contracts, bans and locks |
| `06_seed.sql` | demo data, written by `generate_seed.py` |
| `07_audit.sql` | 17 triggers that write and protect the audit log |
| `08_roles.sh` | five MySQL accounts and the two views that limit access |

Keys and passwords come from environment variables, never from these files.
