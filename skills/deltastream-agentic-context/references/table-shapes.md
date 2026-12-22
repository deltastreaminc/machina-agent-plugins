# Table shapes

One table per question, named in the agent's vocabulary (`customer-status`, `device-readings-recent`; DNS-1123 labels). A table is a Managed Table plus one `INSERT INTO` query; the table's type must match the query's result: a table **with** a `PRIMARY KEY` is written by a Changelog-result query, a table **without** one by a Stream-result query.

## The decision

| The question asks | Shape | Key | Query result |
|---|---|---|---|
| Current state of an entity: status, balance, last reading, latest value | Upsert | the entity | Changelog: a Changelog over the topic, or an aggregate-only `GROUP BY` the entity |
| A rolling or windowed measure: counts, sums, averages over a period | Upsert | entity (+ `window_start, window_end` for windows) | Changelog: windowed `GROUP BY` |
| What happened recently, an event history, evidence | Append | none | Stream: a Stream source without aggregation |
| Top N, who leads, ranking | Append | none | Stream: a top-N sub-select (each rank change is a new row) |
| The first record per key (dedup) | Append | none | Stream: a dedup sub-select |
| An answer needing facts from several feeds | Upsert (or append) with the joined columns denormalized | the entity | join `INSERT INTO`; an Application when stages chain |

When a question fits two rows, prefer upsert: the reading agent gets one row per entity and no history to filter. Choose append only when the question is about events themselves.

## Columns

- Flat, narrow columns named in the agent's vocabulary; wide text goes in a separate table keyed the same way. The reader returns at most about 128 KiB per call: design answers that fit.
- Every table has an event-time column `event_time_ms BIGINT` (epoch milliseconds).
- Declare `NOT NULL` on columns a read depends on. A nullable column stores `0`, an empty string or the epoch for a missing value, so give such columns sentinels the agent can test (`> 0`, `<> ''`).
- Money is `DECIMAL(p,s)`.
- State what a row means, in the agent doc, for every table: the operator has no column comments.

## Retention

Append tables set `'retention.millis' = <n>` (a bare number): the question's look-back window plus a margin. It is fixed at creation. Upsert tables hold current state and need none unless old keys should expire.

## Query shapes (one `INSERT INTO` per table)

Syntax for each lives in `deltastream-streaming-queries`; pick the form:

- **Top N**: write the ranked rows (`rn`, the group, the measure, `event_time_ms`) into an append table; read the current ranking with `argMax(measure, event_time_ms)` per `(group, rn)`, ordered by `rn`.
- **Latest state per key**: a Changelog is a way of reading the records on a topic. With a `PRIMARY KEY`, the last record for a key is that key's latest state. Declare a Changelog over the topic (`deltastream-relations`), then write it into an upsert table:
  ```sql
  INSERT INTO "analytics"."public"."customer-status"
  SELECT customer_id, status, balance, event_time_ms
  FROM "analytics"."public"."customer-changelog";
  ```
  Read the table with `FINAL` so each key returns once ([validation](validation.md)).
- **Measures per key**: when the topic holds events, not state, aggregate them. A `GROUP BY` result is a Changelog keyed by the group columns, and every selected column is a grouped column or an aggregate:
  ```sql
  SELECT customer_id, SUM(amount) AS total, COUNT(*) AS orders, MAX(event_time_ms) AS event_time_ms
  FROM "analytics"."public"."orders"
  GROUP BY customer_id;
  ```
- **Rolling window**: `TUMBLE`, `HOP` or `CUMULATE` with `GROUP BY key, window_start, window_end`, written to a table keyed by `(key, window_start)`; or an `OVER` aggregation for a per-event running value into an append table.
- **Recent events**: `SELECT` the columns, with a filter, into an append table with `retention.millis`.
- **Enrichment**: a temporal join of a Stream with a Changelog of the dimension; interval join for "B within N seconds of A".
- **Evidence and confidence**: add a sample-count column and a confidence or `INSUFFICIENT_DATA` outcome with `HAVING COUNT(*) >= n`, so an agent can say it does not know.
- **Readable reason**: build a `reason` or `summary` `VARCHAR` in SQL with `||`, so the agent quotes it.

Rules every query follows:

- The sink columns are aliased to the table's column names, in order.
- A table's `PRIMARY KEY` matches the query's key columns (the `deltastream-streaming-queries` skill covers row keys).
- Filter test entities and heartbeats inside the query.
- Name the query `<table>-feed`.
- Event-time operators (windows, interval joins) read base Relations; bring an intermediate result through a virtual relation in an Application.
- `count()` over an upsert table counts keys; build an append table over the Stream for "how many events".

## When this pattern fits

Answers that are a function of streamed facts, computed the same way each time. Ad-hoc analytics over large history, free-text search, and answers that need a model to read raw records are not a fit: tell the user.
