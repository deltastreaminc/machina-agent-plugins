# Iceberg REST catalog (`ICEBERG_REST`)

Entity path: `namespace` / `table`. Two uses.

## Table (write target)

| Property | Meaning |
|---|---|
| `iceberg.rest.catalog.namespace.name` | Required; the catalog namespace, with no `.` in it. |
| `iceberg.rest.catalog.table.name` | Optional; default is the relation name. |

A missing table is created.

```sql
CREATE TABLE "pageviews-rest" (viewtime BIGINT, userid VARCHAR, pageid VARCHAR)
WITH ('iceberg.rest.catalog.namespace.name' = 'analytics');
```

## Stream or Changelog (read-only source)

Declared columns must match the Iceberg table's schema. Use `iceberg.rest.catalog.namespace.name` (required), `iceberg.rest.catalog.table.name`, and for a Changelog a `PRIMARY KEY`. `value.format` and `key.*` do not apply to an Iceberg source. For the streaming scan properties (`iceberg.streaming.*`), see [iceberg-glue](iceberg-glue.md).
