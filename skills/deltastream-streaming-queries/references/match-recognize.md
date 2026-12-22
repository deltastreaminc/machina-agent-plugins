# MATCH_RECOGNIZE

Detects event patterns per partition over a Stream.

```sql
SELECT T.aid, T.bid, T.cid
FROM "analytics"."public"."pageviews"
  MATCH_RECOGNIZE (
    PARTITION BY userid
    ORDER BY viewtime
    MEASURES
      A.row_timestamp AS row_timestamp, A.row_key AS row_key, A.row_metadata AS row_metadata,
      A.userid AS aid, B.userid AS bid, C.userid AS cid
    ONE ROW PER MATCH
    AFTER MATCH SKIP TO LAST C
    PATTERN (B A C) WITHIN 1 MINUTE
    DEFINE A AS pageid = 'Order_1', B AS pageid = 'Order_2', C AS pageid = 'Order_3'
  ) AS T
WITH ('timestamp' = 'viewtime');
```

## Clauses

| Clause | Rule |
|---|---|
| `PARTITION BY` | Optional. Output columns start with these. |
| `ORDER BY` | Required. The first key is ascending event time: the source's `'timestamp'` column if set, otherwise `record_timestamp()` (`rowtime()` is rejected in `ORDER BY`, `MEASURES`, and `DEFINE`). Extra ascending or descending keys may follow. |
| `MEASURES` | Required. **Always project** `<var>.row_timestamp AS row_timestamp, <var>.row_key AS row_key, <var>.row_metadata AS row_metadata` from one pattern variable, then your measures. |
| `ONE ROW PER MATCH` | The only output mode; may be omitted. |
| `AFTER MATCH` | `SKIP PAST LAST ROW` (default), `SKIP TO NEXT ROW`, `SKIP TO FIRST <var>`, `SKIP TO LAST <var>`. |
| `PATTERN` | Variables with `\|` alternation, grouping `( )`, quantifiers `+ * ? {n} {n,} {,m} {n,m}`; a trailing `?` makes a quantifier reluctant (`A B*? C`). Greedy by default. |
| `WITHIN <n> <unit>` | After `PATTERN`. Bounds match duration and state. |
| `DEFINE` | Required. A boolean condition per variable; may use aggregates (`AVG(A.price) < 15`). |

- `SELECT *` over a `MATCH_RECOGNIZE` is not allowed: name the columns, or select `T.<measure>`.
- Navigate with `FIRST(var.col[, n])` and `LAST(var.col[, n])`.
- Set source properties after the alias: `) MR WITH ('timestamp' = 'ts', 'source.allow.latency.millis' = 1000)`.
- Keywords are case-insensitive. Every variable in `PATTERN` has a `DEFINE` entry.
- Without `WITHIN`, a greedy pattern grows state until the query fails: always bound it.
- The output is a Stream; its columns are the `PARTITION BY` columns then the measures (the three metadata measures included).
