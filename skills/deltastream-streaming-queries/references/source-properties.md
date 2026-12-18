# Source properties

A source relation takes `WITH (...)` right after it, after its alias, or after a window call or `MATCH_RECOGNIZE` alias, in `FROM`, `JOIN`, or sub-selects:

```sql
FROM "analytics"."public"."pageviews" p WITH ('timestamp' = 'viewtime', 'starting.position' = 'earliest')
```

A value given here overrides the same property on the Relation's DDL. Values are quoted strings or bare numbers.

## Every source

| Property | Meaning |
|---|---|
| `timestamp` | Event-time column: `BIGINT` epoch milliseconds or `TIMESTAMP`. Default: the record's own timestamp. |
| `timestamp.format` | For a `TIMESTAMP` column: `sql` (default) or `iso8601`. |
| `source.allow.latency.millis` | Max lateness before a record is dropped in stateful windowed queries. Default 10000. |
| `source.idle.timeout.millis` | Treat a silent source as idle after this many ms so it does not stall windows and temporal joins. Default none. |
| `idle.source.watermark.advance.millis` | After this many ms of silence, advance the watermark to the newest timestamp seen, releasing buffered results. Default -1 (off). Choose a value at least `source.allow.latency.millis` and below `source.idle.timeout.millis`. |
| `flink.sql.state.ttl` | How long this source's join or aggregation state is kept after it was last touched: `'300s'`, `'5min'`, `'1h'`, `'1d'`. Bounds state in unbounded joins, `DISTINCT`, top-N and deduplication. |
| `source.deserialization.error.handling` | `TERMINATE` (default), `IGNORE`, or `IGNORE_AND_LOG`. |
| `source.deserialization.error.log.topic` | Required with `IGNORE_AND_LOG`: the topic bad records go to. Created when missing. |
| `source.deserialization.error.log.store` | Kafka or Kinesis Store for that topic; default the source's Store. |
| `source.deserialization.error.log.topic.partitions` / `.replicas` | Kafka log topic sizing; give both together. |
| `source.deserialization.error.log.topic.shards` | Kinesis log stream shards. |

```sql
FROM "analytics"."public"."pageviews-error" WITH (
  'source.deserialization.error.handling' = 'IGNORE_AND_LOG',
  'source.deserialization.error.log.store' = 'kafka-dlq',
  'source.deserialization.error.log.topic' = 'bad-records',
  'source.deserialization.error.log.topic.partitions' = 1,
  'source.deserialization.error.log.topic.replicas' = 1)
```

Virtual relations in an Application take none of the starting-position, upsert or error-handling properties.

## Kafka and Kinesis: `starting.position`

Default: `latest` for a Stream, `earliest` for a Changelog.

| Value | Extra property | Stores |
|---|---|---|
| `earliest` | none | Kafka, Kinesis |
| `latest` | none | Kafka, Kinesis |
| `timestamp` | `'starting.position.timestamp.ms' = <epoch ms, > 0>` | Kafka, Kinesis |
| `offsets` | `'starting.position.offsets' = 'partition:0,offset:10;partition:1,offset:200'` | Kafka only |

`starting.position.offsets` and `starting.position.timestamp.ms` require `starting.position`. Offsets are `partition:<n>,offset:<m>` pairs separated by `;`. `starting.position` cannot be combined with `resume.from.query.id` ([lifecycle](lifecycle.md)): a resumed query continues from its saved state.

Kafka extras: `source.kafka.partition.discovery.millis` (default 10000, -1 off); `kafka.consumer.<name>` passes a consumer setting.

## S3

`s3.source.discovery.interval.seconds` (default 10), `s3.source.max.splits.per.interval` (default 20000), `s3.source.max.pending.splits` (default half of the previous). Files are discovered in key order; a file under a smaller key than ones already read is never read.

## Iceberg

The scan start (`iceberg.streaming.starting.strategy`, snapshot id and timestamp, monitor interval, split size) is set on the Iceberg Relation: `deltastream-relations`.

## Change data capture (CDC)

A CDC source is a Stream over a PostgreSQL, Oracle or MongoDB Store, declared with `deltastream-relations`. The query chooses where to start and which slot to use:

```sql
INSERT INTO "analytics"."public"."orders-feed"
SELECT * FROM "analytics"."public"."orders-cdc"
WITH ('postgresql.slot.name' = 'orders_slot', 'scan.startup.option' = 'initial');
```

| Store | Properties |
|---|---|
| PostgreSQL | `postgresql.slot.name` **required**; one slot per running query (an existing slot is reused, a missing one created; the server limits how many slots exist). `postgresql.cdc.table.list`: `schema.table` entries, regular expressions allowed (`public.orders_.*`), required in the DDL or here; the query's value wins. `scan.startup.option`: `initial` (default, snapshot then changes), `latest-offset`, `committed-offset`, `snapshot`. `postgresql.decoding.plugin.name`: `pgoutput` (default), `decoderbufs`, `wal2json`, `wal2json_rds`, `wal2json_streaming`, `wal2json_rds_streaming`. |
| Oracle | `oracle.cdc.table.list`: `SCHEMA.TABLE` entries, regular expressions allowed, quote uppercase names; the query's value wins. `scan.startup.option`: `initial` (default) or `latest-offset`. |
| MongoDB | DDL sets `mongodb.cdc.db.list` and `mongodb.cdc.collection.list`. `scan.startup.option`: `initial` (default), `latest-offset`, or `timestamp` with `mongodb.cdc.startup.timestamp` (a number > 0, epoch milliseconds). `mongodb.cdc.cursor.timeout.disable`: boolean. |

All three accept `cdc.<name>` passthrough settings, values as strings, e.g. `cdc.split.size`, `cdc.fetch.size`, `cdc.heartbeat.interval.ms`, `cdc.connect.pool.size`, `cdc.connect.max-retries`, `cdc.connect.timeout`, `cdc.scan.newly-added-table.enabled`. Oracle also takes `cdc.debezium.<name>`; PostgreSQL takes `cdc.debezium.signal.enabled.channels` and `cdc.debezium.signal.data.collection`. CDC values are JSON. A PostgreSQL source needs `wal_level = logical` and a user who can use or create the slot and publication.
