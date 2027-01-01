# db/demo/

| File | Use |
|---|---|
| `demo_reset.sql` | run before every rehearsal |
| `demo_steps.sql` | database part of the live demo |
| `demo_plan.sql` | query plan before and after indexing |

## Reset

From the repository root, with the `rlms-db` container:

```powershell
docker cp db rlms-db:/tmp/
docker exec -w /tmp/db rlms-db sh -c "mysql -uroot -pdevpass < demo/demo_reset.sql"
```

With Docker Compose, where `db/` is already mounted:

```powershell
docker compose -f docker/docker-compose.yml exec -T -w /docker-entrypoint-initdb.d db sh -c 'MYSQL_PWD=$MYSQL_ROOT_PASSWORD mysql -uroot < demo/demo_reset.sql'
```

## Demo

Open the database and paste the steps of `demo_steps.sql` one at a time. Steps 3 and the last line of step 5 are meant to fail.

```powershell
docker exec -it rlms-db mysql -uroot -pdevpass
```

With Docker Compose running, open the database with:

```powershell
docker compose -f docker/docker-compose.yml exec db sh -c 'MYSQL_PWD=$MYSQL_ROOT_PASSWORD mysql -uroot'
```

For the query plan:

```powershell
Get-Content db/demo/demo_plan.sql | docker exec -i rlms-perf mysql -uroot -pdevpass -t
```
