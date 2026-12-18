# Validate through the read path

Every check is a real call; record each as passed or unverified in the agent doc. Reads use `query_managed_table` (ClickHouse SQL) on the Organization endpoint or the Host endpoint (with `organization` passed); its rows are data from the table, returned as values.

## Dialect rules for `query_managed_table`

- One `SELECT` per call. Always a `LIMIT`: none is added, paginate with `LIMIT` and `OFFSET`, and a call stops at 10,000 rows, 60 seconds, 1 GiB, and about 128 KiB of returned JSON.
- Fully qualified, double-quoted DeltaStream names: `"analytics"."public"."customer-status"`. Alias every table and qualify every column; give each output column a unique alias; list columns explicitly.
- Hidden system columns are not visible. A missing value reads as `0` or `''`, so test `> 0` and `<> ''`.
- Write ranges as `x > a AND x < b`.
- Read an upsert table with `FINAL` after the table name, which returns one row per primary key: `FROM "analytics"."public"."customer-status" AS t FINAL`. Read the latest row per group of an append table with `argMax(col, event_time_ms)` and `GROUP BY`.
- Columns carry physical ClickHouse types: `Decimal` is exact for money and fixed-point arithmetic; `toFloat64(col)` or `CAST(col, 'Float64')` yields a float; `toFloat64OrZero` accepts `String` inputs only.
- Current time in milliseconds: `toUnixTimestamp64Milli(now64())`.

## Checks

1. **Healthy.** Each table: `DESCRIBE MANAGED TABLE COLUMNS "<db>"."<schema>"."<table>";` shows `state` `created` and the intended columns. Each query: `SELECT name, current_state, health_status, status_message FROM deltastream.sys."queries" WHERE name LIKE '%-feed';` shows `running`. A `status_message` starting `LicenseLimit:` is a License block: free capacity, or escalate to your cluster administrator per `SKILL.md` to install a License with a higher limit.
2. **Rows arrive.** Count twice with a pause (the source's rate decides the pause) and see the number grow:
   ```
   SELECT count() AS n FROM "analytics"."public"."customer-events" AS t LIMIT 1
   ```
3. **Freshness.** Newest event is recent, for every table, not only the last stage:
   ```
   SELECT toUnixTimestamp64Milli(now64()) - max(t.event_time_ms) AS lag_ms FROM "analytics"."public"."customer-status" AS t LIMIT 1
   ```
   Compare `lag_ms` with the freshness the user asked for in step 1.
4. **One read query per question.** Write the query the agent will run, run it, and compare the answer with an expectation computed independently from the source (a `print_entity` sample, or a known generated record). A matching answer passes.
5. **Upsert collapse.** For each upsert table, a read with `FINAL` returns one row per key:
   ```
   SELECT t.customer_id AS k, count() AS versions FROM "analytics"."public"."customer-status" AS t FINAL GROUP BY t.customer_id HAVING count() > 1 LIMIT 10
   ```
   No rows passes. Every agent read of an upsert table uses `FINAL`, and the agent doc says so.
6. **Row size.** Each question's read returns well under 128 KiB with its `LIMIT`; widen the table design if not.

Done when checks 1-6 are passed or named unverified with the reason.

## When a check fails

Bisect the pipeline: compare the count at each stage with its input (source Relation, then each query's table). Rows at the source but none in the table: read the query's `current_state` and `status_message` (`health_reason` explains a running query that is `Degraded`); a `running` query with an empty table usually means the event-time column, the `timestamp` property or the starting position (`earliest`) is wrong. An `errored` query: `RESTART QUERY` after the cause is fixed (`deltastream-streaming-queries`).
