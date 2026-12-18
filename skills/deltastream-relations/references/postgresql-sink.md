# PostgreSQL Table (`POSTGRESQL`): lookup or write target

Entity path: `schema` / `table` (the database comes from the Store's connection). A Table Relation reads or writes one PostgreSQL table. To read changes, use [postgresql-cdc](postgresql-cdc.md).

| Property | Meaning |
|---|---|
| `postgresql.db.name` | Required. |
| `postgresql.schema.name` | Required. |
| `postgresql.table.name` | Optional; default is the relation name. |

`PRIMARY KEY (...)` is allowed. A missing table is created; an existing one is validated against the declared columns. Map native types with [types](types.md).

```sql
CREATE TABLE "users-pg" (userid VARCHAR, cnt BIGINT, PRIMARY KEY (userid))
WITH ('postgresql.db.name' = 'app', 'postgresql.schema.name' = 'public', 'postgresql.table.name' = 'users');
```
