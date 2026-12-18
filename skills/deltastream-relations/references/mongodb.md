# MongoDB (`MONGODB`)

Entity path: `database` / `collection`. Collections are never created by a Relation.

## CDC Stream (read changes)

| Property | Meaning |
|---|---|
| `value.format` | `json`. |
| `mongodb.cdc.db.list` | Required. Comma-separated database names. |
| `mongodb.cdc.collection.list` | Required. Comma-separated `<db>.<collection>`. |
| `mongodb.connection.options` | Optional connection options. |

```sql
CREATE STREAM "customers-cdc" (
  op VARCHAR, ts_ms BIGINT, before VARCHAR, after VARCHAR,
  source STRUCT<db VARCHAR, collection VARCHAR, _id VARCHAR>
) WITH ('value.format' = 'json', 'mongodb.cdc.db.list' = 'demodb', 'mongodb.cdc.collection.list' = 'demodb.customers');
```

`before` and `after` hold the whole document as text. Declare them as a `STRUCT` only if every document has the same shape (sample with `print_entity`).

## Table

A Table over an existing collection uses `mongodb.db.name` and `mongodb.collection.name`. Prefer the CDC Stream for reading; a Table Relation on MongoDB is accepted only when the collection exists.
