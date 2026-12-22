# Windows, aggregation, top-N, deduplication

Examples abbreviate relation names; the real statement fully qualifies them.

## Windows

A window function wraps the source and adds `window_start` and `window_end`. Group by both and select them. The source `WITH` goes after the closing parenthesis.

| Window | Syntax | Rule |
|---|---|---|
| Tumbling | `TUMBLE(rel, SIZE 5 SECONDS [, OFFSET n unit])` | none |
| Hopping | `HOP(rel, SIZE 10 SECONDS, ADVANCE BY 5 SECONDS [, OFFSET ...])` | `SIZE` is an integer multiple of `ADVANCE BY` |
| Cumulative | `CUMULATE(rel, SIZE 10 SECONDS, STEP 5 SECONDS [, OFFSET ...])` | `SIZE` is an integer multiple of `STEP` |
| Session | `SESSION(rel, PARTITION BY col, GAP 5 SECONDS)` | no `OFFSET`; not on a Changelog; the result cannot be joined |

Units: `MILLISECOND`, `SECOND`, `MINUTE`, `HOUR`, `DAY` (singular or plural).

```sql
SELECT userid, count(pageid) AS pgcnt, window_start, window_end
FROM HOP(pageviews, SIZE 10 SECONDS, ADVANCE BY 5 SECONDS)
WITH ('timestamp' = 'viewtime', 'starting.position' = 'earliest')
GROUP BY userid, window_start, window_end;
```

- The window input is a Relation or a sub-select `( query )`; a CTE cannot be a window input. For a sub-select input, project `rowtime() AS ts` unchanged inside and add `WITH ('timestamp' = 'ts')` after the window call ([functions](functions.md)).
- Late records (older than the newest timestamp minus `source.allow.latency.millis`, default 10000) are dropped. An idle source stalls windows: set `source.idle.timeout.millis` ([source-properties](source-properties.md)).

## GROUP BY aggregation

`GROUP BY` makes a **Changelog** whose primary key is the group-by columns, so the sink is a Changelog Relation with a matching primary key. For a windowed aggregation the key includes `window_start, window_end`. `HAVING`, `GROUPING SETS`, `ROLLUP` and `CUBE` work. When the sink is a Kafka Changelog with a key, the sink Relation carries `key.columns` listing those columns ([row-keys](row-keys.md)).

`SELECT DISTINCT` is stateful and uses processing time as the row timestamp; bound its state with a per-source `flink.sql.state.ttl`.

## OVER aggregation

```sql
SELECT orderid, category,
  sum(total) OVER (PARTITION BY category ORDER BY record_timestamp()
                   RANGE BETWEEN 30 SECONDS PRECEDING AND CURRENT ROW) AS sum_total
FROM orders;
```

- Row-count frame: `ROWS BETWEEN 10 PRECEDING AND CURRENT ROW`.
- `ORDER BY` is the source's `'timestamp'` column if set, otherwise `record_timestamp()`, or a `rowtime() AS ts` column projected unchanged from a sub-query (`rowtime()` itself is rejected in `OVER` `ORDER BY`; see [functions](functions.md)).
- The input is a Relation or a non-aggregated sub-query (`OVER` aggregation over a `GROUP BY` or window-aggregated sub-query is rejected, even when it projects a time column).
- Every `OVER` in a query uses the same window: one `PARTITION BY`, one `ORDER BY` and one frame.
- `DS_LAG_<TYPE>(value, n)` works as an `OVER` aggregation: [functions](functions.md).

## Top-N

Rank with `ROW_NUMBER()` in a sub-select and filter the rank outside. Top-2 most expensive orders per category:

```sql
SELECT rn, category, price
FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY price DESC) AS rn
      FROM sales)
WHERE rn <= 2;
```

Top-N per window ranks the windowed aggregate:

```sql
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY window_start, window_end ORDER BY total DESC) AS rn
  FROM (SELECT window_start, window_end, city, SUM(price) AS total
        FROM TUMBLE(sales, SIZE 5 SECONDS) WITH ('timestamp' = 'bidtime')
        GROUP BY window_start, window_end, city)
) WHERE rn <= 2;
```

The filter is `rn <= N` or `rn = 1` on the `ROW_NUMBER()` alias in the outer query. Each rank change is emitted as a new row, so a non-windowed top-N is a **Stream** result: the sink is a Stream Relation or an append Managed Table, never one with a `PRIMARY KEY`. A windowed top-N outputs a **Changelog** result.

## Deduplication

Keep the first record per key by event time. The result is a **Stream**:

```sql
SELECT order_id, bidtime, category, price
FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY bidtime ASC) AS row_num
      FROM sales WITH ('timestamp' = 'bidtime'))
WHERE row_num = 1;
```

Keep the last record per key per window: `PARTITION BY window_start, window_end, order_id ORDER BY bidtime DESC` over a `TUMBLE(...)` input, filtered with `rownum = 1`. Set `'timestamp'` on the source when the ordering column is a user timestamp. State grows with distinct keys: add `flink.sql.state.ttl` on the source.
