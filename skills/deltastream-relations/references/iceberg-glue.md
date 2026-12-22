# Iceberg on AWS Glue (`ICEBERG_GLUE`)

Entity path: `database` / `table`. Two uses.

## Table (write target)

| Property | Meaning |
|---|---|
| `iceberg.aws.glue.db.name` | Required. |
| `iceberg.aws.glue.table.name` | Optional; default is the relation name. |

A missing table is created; an existing one is validated against the declared columns.

```sql
CREATE TABLE "pageviews-ice" (viewtime BIGINT, userid VARCHAR, pageid VARCHAR)
WITH ('iceberg.aws.glue.db.name' = 'lake', 'iceberg.aws.glue.table.name' = 'pageviews');
```

## Stream or Changelog (read-only source)

Declared columns must match the Iceberg table's schema. Properties: `iceberg.aws.glue.db.name` (required), `iceberg.aws.glue.table.name` (default: relation name); a Changelog also needs `PRIMARY KEY`. `value.format` and `key.*` do not apply to an Iceberg source. Use only the properties listed here.

Streaming scan: `iceberg.streaming.starting.strategy` is one of `table_scan_then_incremental`, `incremental_from_latest_snapshot`, `incremental_from_latest_snapshot_exclusive`, `incremental_from_earliest_snapshot`, `incremental_from_snapshot_id` (needs `iceberg.streaming.starting.snapshot.id`), `incremental_from_snapshot_timestamp` (needs `iceberg.streaming.starting.timestamp`, epoch ms). Also `iceberg.streaming.monitor.interval.millis`, `iceberg.streaming.split.size`, `timestamp`. An Iceberg TIMESTAMP column is read as microseconds.
