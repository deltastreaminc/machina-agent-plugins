# Managed Table

A table DeltaStream hosts in its Managed Store for you. No external Store: **omit `storeName`** in the tool call. `databaseName` and `schemaName` must match any qualification in the DDL.

```sql
CREATE MANAGED TABLE "orders" (id BIGINT, amount DOUBLE, PRIMARY KEY (id)) WITH ('retention.millis' = '86400000');
CREATE MANAGED TABLE "events" (userid VARCHAR, pageid VARCHAR);
```

| Element | Meaning |
|---|---|
| `PRIMARY KEY (...)` | With it the table is upsert; without it, append-only. |
| `retention.millis` | Optional: how long rows are kept. |
| `timestamp` | Optional: event-time column. |

- No `PARTITION BY` and no Store input.
- A hidden `ds_timestamp` column exists and is not shown by `DESCRIBE`.
- Data is written by an `INSERT INTO` query (not this skill) and read with the `query_managed_table` tool using ClickHouse SQL, fully qualified quoted names, and a `LIMIT` (128 KiB JSON cap). For direct SQL clients (`psql`, `pgx`, `psycopg`) or results larger than 128 KiB, use the [PostgreSQL endpoint](postgres-endpoint.md).
- The Relation stays `pending` while DeltaStream provisions the Organization's Managed Store. The first Managed Table in an Organization can take several minutes to provision. If it stays `pending` or reports a Managed Store provisioning error, stop and escalate to your cluster administrator per `SKILL.md` to check Managed Table storage provisioning for the Organization.
- `DROP MANAGED TABLE` deletes the stored data. If you may need the data back, escalate to your cluster administrator per `SKILL.md` to take a Backup first.
