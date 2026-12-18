# Amazon Kinesis (`KINESIS`)

Source and sink. Stream and Changelog only (no Table). Entity path: `stream`. A stream that does not exist is created by the DDL.

| Property | Meaning |
|---|---|
| `topic` | Kinesis stream name; default is the lowercase relation name. |
| `value.format` | Required: `json` or `primitive`. |
| `topic.shards` | Required when the stream does not exist; when it exists it must equal the current shard count (`DESCRIBE ENTITY`). |
| `timestamp`, `timestamp.format` | Event-time column; see [types](types.md). |

Delivery is at-least-once. Use only the properties in the table above; Kinesis has no key, delivery or upsert settings. `primitive` takes exactly one column (see [types](types.md)). Changelog needs `PRIMARY KEY (...)`.

```sql
CREATE STREAM "events" (id BIGINT, payload VARCHAR)
WITH ('topic' = 'events', 'value.format' = 'json', 'topic.shards' = 1);
```
