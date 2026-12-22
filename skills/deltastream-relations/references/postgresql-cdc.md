# PostgreSQL CDC Stream (`POSTGRESQL`): read changes

Entity path: `schema` / `table` (the database comes from the Store's connection). A Stream whose rows are Debezium change events (envelope in [types](types.md)). Source only. To read or write a table, use [postgresql-sink](postgresql-sink.md).

| Property | Meaning |
|---|---|
| `value.format` | `json`. |
| `key.format` | Optional; only `json`. |
| `postgresql.schema.name` + `postgresql.table.name` | One table. Set both together; the table must already exist and have a primary key. Exclusive with `postgresql.cdc.table.list`. |
| `postgresql.cdc.table.list` | Several tables: `schema.table` entries, regular expressions allowed (`public.orders_.*`). Required in the DDL or in the reading query, and the query's value wins. |
| `postgresql.db.name` | Optional; must equal the database in the Store's connection (filled in when absent). |

```sql
CREATE STREAM "orders-cdc" (
  op VARCHAR, ts_ms BIGINT,
  "before" STRUCT<id BIGINT, amount DOUBLE>, "after" STRUCT<id BIGINT, amount DOUBLE>,
  "source" STRUCT<"db" VARCHAR, "schema" VARCHAR, "table" VARCHAR, "lsn" BIGINT>
) WITH ('value.format' = 'json', 'postgresql.schema.name' = 'public', 'postgresql.table.name' = 'orders');
```

The replication slot, start option and decoding plugin belong to the query that reads the Stream: see Change data capture in `deltastream-streaming-queries`.
