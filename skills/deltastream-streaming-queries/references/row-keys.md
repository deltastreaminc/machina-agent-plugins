# Row keys

A **row key** is the Kafka message key of a record. It exists only on Kafka-backed Streams and Changelogs, and only when the Relation's DDL defines it. The key's shape belongs to the Relation; a query reads it and the sink Relation decides what key the output carries.

## Read a key

`record_key()` returns the key as the Relation's key type, `NULL` when none is defined. Read a struct key field with `record_key()->userid`; in a join, pass the alias: `record_key(u)->userid` ([functions](functions.md)).

```sql
SELECT record_key()->userid AS uid, pageid FROM "analytics"."public"."pageviews";
```

Find a Relation's key definition before using it:

```sql
DESCRIBE STREAM "analytics"."public"."pageviews";
SELECT name, properties FROM deltastream.sys."relations" WHERE name = 'pageviews';
```

The properties `key.format`, `key.type` (or `key.columns`), and `value.columns.exclude` show the key. A key type is a primitive (`SMALLINT`, `INTEGER`, `BIGINT`, `DOUBLE`, `VARCHAR`) or a `STRUCT<...>`.

## Write a key

`INSERT INTO` has no per-query key mapping. The **sink Relation's DDL** says which output columns form the key: its `key.columns` names columns of the sink, and the SELECT's output columns are matched to them **by name**. So alias the SELECT's columns to the sink's column names:

```sql
INSERT INTO "analytics"."public"."user-counts"
SELECT userid, count(*) AS cnt FROM "analytics"."public"."pageviews" GROUP BY userid;
```

with a sink declared `CREATE CHANGELOG "user-counts" (userid VARCHAR, cnt BIGINT, PRIMARY KEY (userid)) WITH ('topic' = 'user-counts', 'value.format' = 'json', 'key.columns' = 'userid', 'key.format' = 'json')`.

## Keys through common queries

- **Group aggregation**: a Changelog keyed by the group-by columns. A windowed aggregation is keyed by `window_start, window_end` and the group columns: the sink's `key.columns` lists them all (`'window_start,window_end,userid'`).
- **Upsert Changelogs** (`'enable.upsert.mode' = true`): the key is the `PRIMARY KEY`; a sink fed from an upsert source is an upsert Changelog too.
- **Temporal and interval joins**: the output carries no automatic key. Set `key.columns` on the sink to the output columns that should form it.
- **Dropping key columns from the value**: a sink with `'key.columns' = 'userid,city'` and `'value.columns.exclude' = 'city'` keeps `city` only in the key.
- **A sink with no key definition** writes records with no key, whatever the sources' keys were.
