# Sink properties

The sink Relation's DDL owns the sink's settings (topic, partitions, formats, key, producer settings, table coordinates, rolling policy). They apply whenever the Relation is written to, so a query inherits them: `deltastream-relations` covers each Store.

`INSERT INTO "<db>"."<schema>"."<sink>" WITH (...) SELECT ...` accepts only these:

| Sink | Property | Meaning |
|---|---|---|
| Kafka Stream or Changelog | `delivery.guarantee` | `at_least_once`, `exactly_once`, or `none`. `exactly_once` commits on each checkpoint: downstream consumers read with `isolation.level=read_committed` and see extra delay. |
| Kafka Stream or Changelog | `kafka.producer.<name>` | A producer setting for this query; it overrides the Relation's own. |
| ClickHouse Table | `sink.max.record.size.bytes` | Largest record written, bytes (default 5242880). |

```sql
INSERT INTO "analytics"."public"."pageviews-copy" WITH ('delivery.guarantee' = 'exactly_once')
SELECT viewtime, userid, pageid FROM "analytics"."public"."pageviews";

INSERT INTO "analytics"."public"."pageviews-ch" WITH ('sink.max.record.size.bytes' = 1048576)
SELECT viewtime, userid, pageid FROM "analytics"."public"."pageviews";
```

A property not in this table is refused with an "Unsupported property" diagnostic. Source properties belong on the source relation, not here.

## What the sink must be

- The sink exists and is Ready; its type matches the result (Stream result into a Stream, Changelog result into a Changelog); its columns match the SELECT's in count, order and type.
- The Store's role allows writing: Kafka, Kinesis, S3, PostgreSQL, Iceberg (a Table Relation), MongoDB, ClickHouse, Snowflake and Databricks (Table Relations). Oracle, Salesforce and Iceberg Unity are source-only.
- When the sink is a Changelog or has a primary key, the query's primary key is compatible with it ([row-keys](row-keys.md)).
- An upsert source feeds an upsert Changelog sink.
- Several `INSERT INTO`s into one sink agree on type, column count, order and types.
- Per-store sink behavior to know: Snowflake and Kinesis are at-least-once; Snowflake, Databricks and S3 are insert-only; an Iceberg sink is a Table Relation.
