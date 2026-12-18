# Create and drop an Entity

Use this when a topic, stream, database or schema must exist in a Store before a `write_entity`, a sample or a Relation's DDL needs it, or when the user names an Entity to remove. A Relation's own DDL creates its backing topic or table, so defining a Relation needs no `CREATE ENTITY`.

An **Entity** is an object inside a Store: a Kafka topic, a Kinesis stream, a database, a schema, a table. `CREATE ENTITY` runs on `create_resource` and `DROP ENTITY` on `drop_resource`, both requiring `admin` or a role with the required Store/entity grants. Reading Entities: [sampling](sampling.md).

## 1. Check the Store kind

Find the Store's row in the table below, and the level you want in its "creates" cell. A kind or level that the table lists as refused cannot be created through `CREATE ENTITY`: define a table with the Relation DDL ([kafka](kafka.md) and the other Store references).

| Store kind | `CREATE ENTITY` creates | WITH properties | `DROP ENTITY` removes |
|---|---|---|---|
| Kafka | a topic | `kafka.partitions` (required, positive integer), `kafka.replicas` (required, positive integer); any additional `'key'=value` Kafka topic configs (string, numeric, or boolean, for example `'retention.ms'=604800000`, `'retention.bytes'='1073741824'`, `'cleanup.policy'='delete'`, `'min.insync.replicas'='2'`) are forwarded to the broker | the topic on the broker |
| Kinesis | a stream | `kinesis.shards` (optional, a positive integer, default 1) | the stream in Kinesis |
| PostgreSQL | a schema (`CREATE SCHEMA`) | none | a schema with `DROP SCHEMA`, refused while it holds objects; a table with `DROP TABLE`, refused while other objects depend on it |
| Oracle | refused by the Store: a schema create needs DBA privileges, a table comes from a query | none | a schema with `DROP USER ... CASCADE`, which removes everything in it; a table with `DROP TABLE` |
| ClickHouse | a database (`CREATE DATABASE IF NOT EXISTS`) | none | a database or a table, with `DROP ... IF EXISTS` |
| Snowflake | a database or a schema (`CREATE ... IF NOT EXISTS`) | none | a database, schema or table, with `DROP ... IF EXISTS` |
| Databricks | a catalog or a schema | none | a catalog, schema or table, with no force flag sent |
| Iceberg Glue | a database | none | a database (`DeleteDatabase`) or a table (`DeleteTable`) |
| Iceberg REST, Iceberg Unity | a namespace | none | a table, or a namespace (`DropNamespace`) |
| MongoDB | a database other than `admin` | none | a database or a collection, never in `admin` |
| S3 | refused | none | one object; a folder is refused |
| Salesforce | refused | none | refused |

Done when the Store kind's row allows the statement and the property list matches the row.

## 2. Create

```sql
CREATE ENTITY "orders" IN STORE "orders-kafka" WITH ('kafka.partitions'=3, 'kafka.replicas'=2);
CREATE ENTITY "analytics" IN STORE "pg-main";
```

A deeper level takes the dotted path, `"db"."schema"`; its path levels per Store are in [sampling](sampling.md). ClickHouse and Snowflake creates succeed when the Entity exists already.

Done when `LIST ENTITIES IN STORE "<store>";` (add `IN "<parent>"` for a deeper level) shows the new name.

## 3. Drop

Drop an Entity the user named. Show the user the Entity, its Store and the "removes" cell of its row, and send the statement after they approve:

```sql
DROP ENTITY "orders" IN STORE "orders-kafka";
```

Done when `LIST ENTITIES` no longer shows the name.

## Errors

The caller sees one of these error messages; match it to its cause and next step:

| Text | Cause and next step |
|---|---|
| "requested Store operation is not supported for this Store kind" | The kind or level refuses the verb: an S3 or Salesforce create, or a Snowflake table create (the Snowflake table level has no create). Pick a level the table allows. |
| "entity path is not supported for this Store operation" | The path has the wrong depth or an invalid name. Rebuild it from the Store's path levels. |
| "entity settings are not supported for this Store kind" | The kind takes no properties, or a value is out of range (the server rejects an unknown or malformed property before any call to the Store). Send the statement without `WITH`, or with the row's properties. |
| "kafka topic settings are not supported" | A malformed Kafka topic setting (for example an empty property name). Supply valid `'key'='value'` pairs. |
| "store entity request is invalid" | The Store refused the arguments: an Oracle table create, a MongoDB `admin` target, or a Glue drop of a missing database or table. Check the name and level in the table. |
| "requested Store entity was not found" | The Entity is absent. `LIST ENTITIES` shows what exists. |
| "requested Store entity already exists" | The Entity exists. Use it, or drop it first with the user's approval. |
| "store operation is unavailable" | The Store did not answer, or refused the change: a non-empty PostgreSQL schema drop, or an Oracle schema create (it needs DBA privileges), lands here. Read the Store's `status_message` (`query_catalog`), then empty the schema or retry. |
