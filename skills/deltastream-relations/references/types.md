# Data types and how source data maps to them

## DeltaStream types

| Type | Notes |
|---|---|
| `BOOLEAN` | true / false |
| `VARCHAR`, `VARCHAR(n)` | Text; n up to 2,147,483,647. |
| `TINYINT`, `SMALLINT`, `INTEGER`, `BIGINT` | 1, 2, 4, 8-byte signed integers |
| `FLOAT`, `DOUBLE` | 4-byte, 8-byte floating point |
| `DECIMAL(p,s)` | p 1..38, s 0..p; plain `DECIMAL` is (10,0) |
| `DATE` | 0000-01-01 to 9999-12-31 |
| `TIME(p)` | p 0..9, default 0 |
| `TIMESTAMP(p)` | No zone; p 0..9, default 6 |
| `TIMESTAMP_LTZ(p)` | A UTC instant; p default 6 |
| `VARBINARY(n)`, `BYTES` | Binary; `BYTES` is the maximum-length form |
| `ARRAY<t>` | One-indexed |
| `MAP<k,v>` | Key order not guaranteed |
| `STRUCT<name type, ...>` | Quote field names that have capitals or are reserved words: `STRUCT<"userId" VARCHAR>` |

Columns are nullable unless declared `NOT NULL`. Unquoted names are lowercased; quote anything case-sensitive or reserved.

## The `timestamp` column

`'timestamp' = '<column>'` names a `BIGINT` (epoch **milliseconds**, UTC) or `TIMESTAMP` column. `'timestamp.format'` is `sql` (default, `2011-12-03 10:15:30`) or `iso8601` for TIMESTAMP columns. Without it the record's own timestamp (Kafka, Kinesis) is used. For Iceberg, an Iceberg TIMESTAMP is read as microseconds.

## JSON values (`value.format` = `json`, `jsonl`)

- A missing field is `NULL`; an undeclared field is ignored.
- `BOOLEAN`: the strings `"true"`/`"false"` convert; any other string or number becomes `false`.
- Integers and floats: a numeric string converts. A non-numeric string, a value out of range (130 into `TINYINT`), or a fraction into an integer type fails the record (deserialization error). `DECIMAL` overflowing its precision gives `NULL`.
- `VARCHAR` accepts strings, numbers and booleans (stringified).
- `DATE`, `TIME`, `TIMESTAMP`, `TIMESTAMP_LTZ` must be JSON **strings** (`"2019-12-26"`, `"16:15:14"`, `"2011-12-03 10:15:30"`, `"2021-05-31 16:15:14.528Z"`). A number or invalid date fails the record. Epoch numbers belong in a `BIGINT` column.
- `VARBINARY`/`BYTES` is a base64 string.
- `ARRAY<t>` elements convert as above; `MAP` values must convert or the record fails; `STRUCT` ignores undeclared fields and gives `NULL` for missing ones.

Sample-to-type guide: JSON integer `BIGINT`; JSON decimal `DOUBLE` (or `DECIMAL(p,s)` for money); `true`/`false` `BOOLEAN`; date-time string `TIMESTAMP`; epoch number `BIGINT`; object `STRUCT` (stable fields) or `MAP<VARCHAR,VARCHAR>` (free-form); array `ARRAY<t>`; mixed or unknown `VARCHAR`.

## Primitive format (`value.format` = `primitive`, Kafka and Kinesis)

The record is one raw value read as the single declared column's type (`VARCHAR`, a numeric type, `VARBINARY`). A type that does not match the bytes does not fail: it returns garbage. Declare exactly one column. A primitive Kafka **key** (`key.format` = `primitive`) must be `SMALLINT`, `INTEGER`, `BIGINT`, `DOUBLE`, `VARCHAR` or `VARBINARY`; Kinesis keys are JSON only.

## Avro (`value.format` = `avro`, Kafka)

Avro needs a schema registry attached to the Kafka Store (see [kafka](kafka.md)). Primitive Avro types map to the same-named DeltaStream types (`string` to `VARCHAR`, `int` to `INTEGER`, `long` to `BIGINT`, `float` to `FLOAT`, `double` to `DOUBLE`, `boolean` to `BOOLEAN`, `bytes` to `BYTES`); `record` maps to `STRUCT`, `array` to `ARRAY`, `map` to `MAP`; a union with `null` is a nullable column. Declare the columns from a sample (`print_entity` decodes Avro through the registry); a column whose type the planner cannot reconcile with the registry schema is rejected with a diagnostic naming it.

## Native database types to DeltaStream types

Use these when a Table or CDC Stream is declared over an existing table (`DESCRIBE ENTITY` shows the native types).

**PostgreSQL**: `BOOLEAN` BOOLEAN; `SMALLINT`/`INT2`/`SMALLSERIAL` SMALLINT; `INTEGER`/`INT`/`INT4`/`SERIAL` INTEGER; `BIGINT`/`INT8`/`BIGSERIAL` BIGINT; `REAL`/`FLOAT4` FLOAT; `FLOAT8`/`DOUBLE PRECISION` DOUBLE; `NUMERIC`/`DECIMAL(p,s)` DECIMAL(p,s); `DATE` DATE; `TIME` TIME; `TIMESTAMP` TIMESTAMP; `CHAR`/`VARCHAR`/`TEXT` VARCHAR; `BYTEA` BYTES. Other types are not supported.

**Oracle**: `NUMBER(p,s)` with s <= 0 maps by p-s: < 3 TINYINT, < 5 SMALLINT, < 10 INTEGER, < 19 BIGINT, 19..38 DECIMAL(p-s,0), > 38 VARCHAR; `NUMBER(p,s)` with s > 0 DECIMAL(p,s); `NUMBER(1)` BOOLEAN; `FLOAT`/`BINARY_FLOAT` FLOAT; `DOUBLE PRECISION`/`BINARY_DOUBLE` DOUBLE; `DATE`/`TIMESTAMP` TIMESTAMP; `TIMESTAMP WITH TIME ZONE`/`WITH LOCAL TIME ZONE` TIMESTAMP_LTZ; `CHAR`/`VARCHAR2`/`CLOB`/`XMLType` VARCHAR; `BLOB`/`ROWID` BYTES; `INTERVAL` BIGINT.

**ClickHouse** (what a DeltaStream column becomes): BOOLEAN Boolean; VARCHAR/VARBINARY String; TINYINT/SMALLINT/INTEGER/BIGINT Int8/Int16/Int32/Int64; DECIMAL Decimal(P,S); FLOAT Float32; DOUBLE Float64; DATE Date32; TIMESTAMP and TIMESTAMP_LTZ DateTime64(P); ARRAY Array; MAP Map; STRUCT Tuple. Nullable DeltaStream columns write defaults for missing values (empty string, 0, false, epoch), so declare `NOT NULL` for exact semantics.

**Snowflake, Databricks, Iceberg, S3, MongoDB tables**: declare the DeltaStream type that matches the native column in the table above (integers, `DOUBLE`, `VARCHAR`, `BOOLEAN`, `DATE`, `TIMESTAMP`, `TIMESTAMP_LTZ`, `DECIMAL`); the planner checks an existing table's columns and rejects a mismatch with a diagnostic naming the column.

**Change-data-capture rows** are Debezium envelopes. PostgreSQL: `op VARCHAR, ts_ms BIGINT, "before" STRUCT<...table columns...>, "after" STRUCT<...>, "source" STRUCT<"db" VARCHAR, "schema" VARCHAR, "table" VARCHAR, "lsn" BIGINT>`. MongoDB: `op VARCHAR, ts_ms BIGINT, before VARCHAR, after VARCHAR, source STRUCT<db VARCHAR, collection VARCHAR, _id VARCHAR>` (`before`/`after` hold the whole document as text; use a `STRUCT` only when every document has the same shape). For Oracle and any other CDC feed, sample with `print_entity` and copy the envelope you see.
