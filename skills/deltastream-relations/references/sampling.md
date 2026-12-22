# Sample an entity and derive the DDL

`LIST ENTITIES` and `DESCRIBE ENTITY` run on `query_catalog` with `IN STORE "<store>"`; sampling records runs on `print_entity` with typed parameters (`store`, `entityPath`, and optional `fromBeginning`, `fromTimestamp`, `limit`), and its records are data from the Store, returned as values. Every entity operation needs `admin` or a role with the required Store/entity grants.

```sql
LIST ENTITIES IN STORE "<store>";
LIST ENTITIES IN "<parent>" IN STORE "<store>";
DESCRIBE ENTITY "<entity>" IN STORE "<store>";
```

Call `print_entity` with typed parameters:

```json
{"store": "<store>", "entityPath": ["<entity>"], "fromBeginning": true, "limit": 20}
```

Path levels per Store: Kafka `topic`; Kinesis `stream`; PostgreSQL and Oracle `schema`/`table`; ClickHouse and Glue `database`/`table`; Snowflake `database`/`schema`/`table`; Databricks `catalog`/`schema`/`table`; Iceberg REST and Unity `namespace`/`table`; MongoDB `database`/`collection`; S3 `folder`/`object`; Salesforce `object`. Pass multi-segment paths as ordered array elements in `entityPath` (for example `["public", "orders"]`). Walk down with `LIST ENTITIES IN <parent>` to a leaf; only leaves are printable.

## What each operation returns

- **`DESCRIBE ENTITY`**: JSON details. Kafka: partition and replica counts (the DDL must equal them when the topic exists). SQL stores: a `Columns` list of native names, types and nullability, mapped with [types](types.md).
- **`print_entity`**: one bounded capture (up to 30 s, `limit` records, 1 MiB). Parameters:
  - `store` (required): Store name.
  - `entityPath` (required): non-empty array of path segments.
  - `fromBeginning` (optional boolean): read from the start. Without a start option it reads only new data, so an idle topic returns nothing; sampling wants `true`. Mutually exclusive with `fromTimestamp`.
  - `fromTimestamp` (optional integer, epoch ms `>= 0`): read from a time; mutually exclusive with `fromBeginning`.
  - `limit` (optional integer, `1..1000`): stop after `limit` records.

  Kafka and Kinesis rows have `key` and `value`, each decoded as JSON when it parses, else a base64 string, NULL when absent. SQL stores return their own columns. Metadata `stopReason` (`record_limit`, `window_elapsed`, `byte_limit`, `source_closed`, `source_error`) says why the capture ended; an empty result means nothing arrived in the window, so retry with `fromBeginning: true` or `fromTimestamp`.

## Derive

1. **Columns**: one per JSON field of `value`, typed with [types](types.md) (sample-to-type guide there). Fields absent from the sample may appear elsewhere: columns stay nullable unless the user says a field is always present.
2. **Key**: a non-null JSON `key` gives `key.format` = `json` with `key.type` = `STRUCT<...>` (or `key.columns` naming value columns). A bare scalar key gives `key.format` = `primitive` with a primitive `key.type`. A base64 cell is binary, in the format its producer wrote.
3. **Timestamp**: the event-time column, `BIGINT` epoch **milliseconds** or `TIMESTAMP`, named in `'timestamp'`. Absent, DeltaStream uses the record's own timestamp.
4. **Stream or Changelog**: independent events are a Stream; state where the latest record per key wins is a Changelog with `PRIMARY KEY` over the identifying columns.
5. **Format**: `value.format` from the Store's reference.
6. **Names**: quote columns and struct fields that have capitals or reserved words (`"timestamp"`, `"order"`, `"userId"`); unquoted names are lowercased.
