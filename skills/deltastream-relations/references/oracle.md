# Oracle (`ORACLE`)

**Source only**: CDC Stream. No Table. Entity path: `schema` / `table`; the table must already exist.

| Property | Meaning |
|---|---|
| `value.format` | `json`. |
| `oracle.cdc.table.list` | Optional in the DDL; may instead be set at query time (the query-time value wins). Comma-separated `SCHEMA.TABLE` entries; regular expressions allowed. |

```sql
CREATE STREAM "orders-ora" (
  op VARCHAR, ts_ms BIGINT,
  "before" STRUCT<ID BIGINT, AMOUNT DECIMAL(10,2)>, "after" STRUCT<ID BIGINT, AMOUNT DECIMAL(10,2)>
) WITH ('value.format' = 'json', 'oracle.cdc.table.list' = 'SALES.ORDERS');
```

Oracle names are upper case and case-sensitive: quote struct fields as listed by `DESCRIBE ENTITY`. Type mapping is in [types](types.md); sample with `print_entity` and copy the envelope you see.
