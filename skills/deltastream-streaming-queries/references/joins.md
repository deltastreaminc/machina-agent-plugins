# Joins

Relations are fully qualified in the real statement; examples below abbreviate them to `pageviews`, `users` and so on. Source properties go right after each relation: `FROM pageviews p WITH ('timestamp' = 'viewtime')`. Join types are `INNER`, `LEFT` and (interval joins only) `FULL`. There is no `RIGHT` join. `ON` is equality.

| Join | Left ⨝ right | Types | Result |
|---|---|---|---|
| Interval | Stream ⨝ Stream | INNER, LEFT, FULL | Stream |
| Temporal | Stream ⨝ Changelog | INNER, LEFT | Stream |
| Regular equi-join | Stream ⨝ Stream, no time bound | INNER, LEFT, FULL | needs state TTL |
| Changelog | upsert Changelog ⨝ upsert Changelog | INNER | Changelog |
| Lookup | Stream ⨝ Table | LEFT | Stream |
| Multi-way | Stream ⨝ 2+ Relations | INNER, LEFT | Stream |
| `CROSS JOIN UNNEST` | Relation ⨝ array or map column | CROSS, LEFT | see [set-ops-and-subqueries](set-ops-and-subqueries.md) |

## Interval join (Stream, Stream)

Matches records whose event times are within a bound. Bound it with `WITHIN`:

```sql
SELECT p.userid AS userid, u.gender, p.pageid
FROM pageviews p WITH ('timestamp' = 'viewtime')
JOIN users u WITH ('timestamp' = 'registertime')
WITHIN 10 seconds
ON u.userid = p.userid;
```

- `WITHIN n unit` is symmetric: either side's record may be up to n earlier or later. Units: `milliseconds`, `seconds`, `minutes`, `hours`, `days`.
- `WITHIN (before, after)` is asymmetric: `left_ts BETWEEN right_ts - before AND right_ts + after`, e.g. `WITHIN (10 minutes, 30 seconds)`.
- Event-time predicates in `ON` bound the join too: `ON a.key1 = b.key1 AND rowtime(a) >= rowtime(b) AND rowtime(a) < rowtime(b) + INTERVAL '5' MINUTE`. When selecting `rowtime()` from both sides, cast all but one (`CAST(rowtime(b) AS TIMESTAMP_LTZ(3))`): a query result holds at most one event-time column ([functions](functions.md)).
- A self-join works the same way, with two aliases of one Stream.
- A bursty or idle side holds results back: see `idle.source.watermark.advance.millis` and `source.idle.timeout.millis` in [source-properties](source-properties.md).

## Temporal join (Stream, Changelog)

Matches each Stream record with the Changelog row that was current at the record's timestamp:

```sql
SELECT p.userid AS pvid, u.gender, p.pageid
FROM pageviews p WITH ('timestamp' = 'viewtime')
JOIN users_log u WITH ('timestamp' = 'registertime')
ON u.userid = p.userid;
```

- The Changelog is persisted, and `ON` names **all** of its `PRIMARY KEY` columns.
- The Stream's join column is `NOT NULL`.
- No `WITHIN`.
- A sub-select may be the Stream side; the Changelog side is a persisted Relation, never a sub-select.
- An idle Changelog holds results back: add `'source.idle.timeout.millis'` on the Changelog.

## Regular equi-join (unbounded)

A Stream-Stream join with no `WITHIN` and no event-time predicate keeps every record in state. Bound the state with a per-source TTL: `FROM a WITH ('flink.sql.state.ttl' = '1h') JOIN b WITH ('flink.sql.state.ttl' = '1h') ON a.id = b.id`.

## Changelog join (Changelog, Changelog)

Both sides are persisted Changelogs with `'enable.upsert.mode' = true` (a Kafka property of the Relation). `INNER` only, no `WITHIN`, no sub-selects or virtual relations. At least one side has all its primary-key columns in `ON`, and every primary-key column is in the `SELECT`. The result is an upsert Changelog whose primary key is both sides' key columns, so the sink Relation is a Changelog with that key.

## Lookup join (Stream, Table)

Looks up the current row of a table per Stream record (processing-time semantics). There is no special keyword:

```sql
SELECT p.userid, p.pageid, u.city
FROM pageviews p LEFT JOIN users_info u ON p.userid = u.userid;
```

- The right side is a Table Relation on a **PostgreSQL** Store.
- The left side is a persisted Stream, not a sub-select or virtual relation.
- Not allowed inside a multi-way join.

## Multi-way join

```sql
SELECT c.userid, c.pageid, i.adid, v.amount
FROM clicks c
JOIN impressions i WITHIN 5 minutes ON c.userid = i.userid
JOIN conversions v WITHIN (10 minutes, 30 seconds) ON c.userid = v.userid;
```

- The left-most relation is a Stream; the right sides are persisted Relations of one type (all Streams, or all non-upsert Changelogs). `INNER` and `LEFT` only.
- Each `ON` references the base relation and its own right side. For Changelog right sides, `ON` carries the full primary key.
- No Changelog-Changelog and no lookup inside it. The result is a Stream.

## Session windows

A relation produced by a `SESSION` window cannot be joined.
