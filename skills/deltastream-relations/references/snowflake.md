# Snowflake (`SNOWFLAKE`)

**Sink only**, insert-only, at-least-once. Table Relation. Entity path: `database` / `schema` / `table`.

| Property | Meaning |
|---|---|
| `snowflake.db.name` | Required. |
| `snowflake.schema.name` | Required. |
| `snowflake.table.name` | Optional; default is the relation name. Created if missing. |

```sql
CREATE TABLE "pageviews-sf" (viewtime BIGINT, userid VARCHAR, pageid VARCHAR)
WITH ('snowflake.db.name' = 'ANALYTICS', 'snowflake.schema.name' = 'PUBLIC', 'snowflake.table.name' = 'PAGEVIEWS');
```

Copy the identifier case from `LIST ENTITIES`.
