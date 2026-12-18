# Iceberg on Databricks Unity (`ICEBERG_DATABRICKS_UNITY`)

Entity path: `namespace` / `table`. **No Table**: declare a Stream or Changelog over an existing Iceberg table. Source only.

```sql
CREATE STREAM "events-unity" (id BIGINT, name VARCHAR)
WITH ('iceberg.rest.catalog.namespace.name' = 'analytics');
```

Columns must match the table's schema (`DESCRIBE ENTITY`). `value.format` and `key.*` do not apply to an Iceberg source. Properties: `iceberg.rest.catalog.namespace.name` (required), `iceberg.rest.catalog.table.name` (default: relation name), and the streaming scan properties in [iceberg-glue](iceberg-glue.md). If the planner rejects the DDL for a missing or unknown property, the `diagnostic` names it; add it and send again.
