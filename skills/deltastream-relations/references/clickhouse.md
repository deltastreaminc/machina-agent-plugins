# ClickHouse (`CLICKHOUSE`)

User-managed ClickHouse. **Sink only**: a Table Relation to write into. Entity path: `database` / `table`.

| Property | Meaning |
|---|---|
| `clickhouse.db.name` | Required. |
| `clickhouse.table.name` | Optional; default is the relation name. |
| `clickhouse.cluster.name` | Optional; creates the table `ON CLUSTER` this cluster. |

Quote the values as identifiers (double quotes) when the name is a reserved word such as `default`. A missing table is created; an existing one is validated. Nullable DeltaStream columns are written as defaults, so use `NOT NULL` for exact values; type mapping is in [types](types.md).

```sql
CREATE TABLE "pageviews-ch" (viewtime BIGINT, userid VARCHAR, pageid VARCHAR)
WITH ('clickhouse.db.name' = "default", 'clickhouse.table.name' = "pageviews");
```

This is distinct from a Managed Table (see [managed-table](managed-table.md)).
