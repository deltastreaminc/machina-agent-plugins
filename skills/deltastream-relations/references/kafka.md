# Kafka-compatible Stores (`KAFKA`)

Apache Kafka, Confluent, Redpanda and WarpStream. Source and sink. Supports Stream and Changelog only (no Table). `storeName` is the Kafka Store; the entity is a topic (path: `topic`). A topic that does not exist is created by the DDL.

## Properties (WITH)

| Property | Meaning |
|---|---|
| `topic` | Topic name; default is the lowercase relation name. Case-sensitive. |
| `value.format` | Required: `json`, `avro` or `primitive`. The query engine also takes `protobuf`; DeltaStream does not. |
| `topic.partitions`, `topic.replicas` | Set both or neither, each at least 1. Needed to create a topic that does not exist. When it exists they must **equal** its current counts (`DESCRIBE ENTITY`). |
| `kafka.topic.<name>` | Topic config applied only when the DDL creates the topic, e.g. `'kafka.topic.retention.ms' = '172800000'`. |
| `timestamp`, `timestamp.format` | Event-time column; see [types](types.md). |
| `key.format` | `json`, `avro` or `primitive`. Required when `key.type` is set. Defaults to `value.format` for upsert changelogs. |
| `key.type` | The key's type: `STRUCT<userid VARCHAR>` or, with `key.format` = `primitive`, one of `INTEGER`, `BIGINT`, `SMALLINT`, `DOUBLE`, `VARCHAR`, `VARBINARY`. |
| `key.columns` | Comma-separated value columns that form the key. Cannot be combined with `key.type`. |
| `value.columns.exclude` | Needs `key.columns`; the excluded columns must be the last columns declared and also listed in `key.columns`. |
| `delivery.guarantee` | `at_least_once` (default), `exactly_once`, `none`. |
| `sink.timestamp.column` | `BIGINT`/`TIMESTAMP`/`TIMESTAMP_LTZ` column used as the written record's timestamp. |
| `kafka.producer.<name>` | Kafka producer settings used whenever the Relation is written to. |

Changelog: `PRIMARY KEY (col, ...)` is required. `'enable.upsert.mode' = true` derives the Kafka key from the `PRIMARY KEY` (null-value records are deletes): then do **not** set `key.columns` or `key.type`; `key.format` defaults to `value.format`.

The Store's `topic_create_prefix`, when set, is added only to a topic the DDL names implicitly; an explicit `topic` is used as written.

## WarpStream

On a WarpStream Store every Stream and Changelog **requires** these producer properties:

```
'kafka.producer.request.timeout.ms' = '60000',
'kafka.producer.delivery.timeout.ms' = '120000',
'kafka.producer.linger.ms' = '100',
'kafka.producer.batch.size' = '1048576'
```

Add all four to the WITH clause.

## Avro

`'value.format' = 'avro'` (and `key.format` = `avro`) needs a schema registry attached to the Store (`'schema_registry.name'` on the Store; check `LIST SCHEMA_REGISTRIES;`). The subject names must follow the default TopicNameStrategy (`<topic>-value`, `<topic>-key`). The Relation stays `pending` until the registry is Ready. Optional base-schema properties for writes: `avro.base.schema.store` (default: the current Store), `avro.base.subject.key`, `avro.base.subject.value`; fields with the same name and type keep the base schema's `doc` and `logicalType`.

## Examples

```sql
CREATE STREAM "pageviews" (viewtime BIGINT, userid VARCHAR, pageid VARCHAR)
WITH ('topic' = 'pageviews', 'value.format' = 'json', 'timestamp' = 'viewtime');

CREATE STREAM "pageviews-new" (viewtime BIGINT, userid VARCHAR, pageid VARCHAR)
WITH ('topic' = 'pageviews_new', 'value.format' = 'json', 'topic.partitions' = 1, 'topic.replicas' = 1);

CREATE STREAM "pageviews-avro" (viewtime BIGINT, userid VARCHAR, pageid VARCHAR)
WITH ('topic' = 'pageviews_avro', 'key.format' = 'avro', 'key.type' = 'STRUCT<userid VARCHAR>', 'value.format' = 'avro');

CREATE CHANGELOG "users" (userid VARCHAR, region VARCHAR, PRIMARY KEY (userid))
WITH ('topic' = 'users', 'value.format' = 'json', 'enable.upsert.mode' = true);
```

A Stream and a Changelog may be declared over the same topic (the Changelog needs the producer to key records by the primary key).
