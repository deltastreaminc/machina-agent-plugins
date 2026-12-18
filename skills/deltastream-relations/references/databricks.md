# Databricks (`DATABRICKS`)

**Sink only**, insert-only, exactly-once. Table Relation. Entity path: `catalog` / `schema` / `table`.

| Property | Meaning |
|---|---|
| `databricks.catalog.name` | Required. |
| `databricks.schema.name` | Required. |
| `databricks.table.name` | Optional; default is the relation name. |
| `table.data.file.location` | Optional; default `s3://<Store bucket>/<org>/<database>/<schema>/<relation>`. S3 directory for the table's files, a full path or relative to the Store's bucket. The bucket must be the Store's `databricks.cloud.s3.bucket`. |

A missing table is created; an existing one is validated against the declared columns, and a catalog, schema or name mismatch fails.

```sql
CREATE TABLE "pageviews-dbx" (viewtime BIGINT, userid VARCHAR, pageid VARCHAR)
WITH ('databricks.catalog.name' = 'main', 'databricks.schema.name' = 'default', 'databricks.table.name' = 'pageviews', 'table.data.file.location' = 'pageviews/');
```
