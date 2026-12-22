# Set operations, CTEs, sub-selects, UNNEST

Examples abbreviate relation names; the real statement fully qualifies them (a CTE name is the one bare name).

## Set operations

`UNION [ALL]`, `INTERSECT [ALL]`, `EXCEPT [ALL]`, chained and parenthesized, in an `INSERT INTO` query:

```sql
((SELECT accid, city FROM s1) UNION ALL (SELECT * FROM s2))
INTERSECT
(SELECT eid, area FROM s3)
```

- Every operand is a Stream or every operand is a Changelog; never mixed.
- Same column count, positionally compatible types; names come from the first operand.
- Changelog operands share the same `PRIMARY KEY` columns and the same upsert mode.
- Table sources are not allowed as operands.
- Only `UNION ALL` is stateless; the others keep state: set `flink.sql.state.ttl` on the sources.
- `QUERY WITH (...)` appears once, at the very end of the outermost expression.

## CTEs

```sql
INSERT INTO "analytics"."public"."large-orders"
WITH filtered AS (SELECT order_id, amount FROM "analytics"."public"."orders" WHERE amount > 100),
     tagged AS (SELECT *, 'large' AS tag FROM filtered)
SELECT order_id, amount, tag FROM tagged;
```

A CTE sees earlier CTEs, can be self-joined, and can feed `MATCH_RECOGNIZE`. It cannot be a window function's input. Its body is one `SELECT`. A CTE belongs to one statement; share a result across statements with a virtual relation in an Application ([application](application.md)).

## Sub-selects

A sub-select sits in `FROM`, as a join side, or as a window input. Its column names are unique; qualify columns by giving it an alias. `rowtime()` runs only on a direct Stream or Changelog, never on a sub-select or CTE; to carry event time out, project `rowtime() AS rt` unchanged inside, then use `WITH ('timestamp' = 'rt')` on an outer join or window, or `ORDER BY rt` in an outer `OVER` ([functions](functions.md)):

```sql
SELECT ... FROM (SELECT rowtime() AS rt, * FROM pageviews) p WITH ('timestamp' = 'rt') JOIN ...
```

A sub-select is not persisted, so it cannot be a multi-way join's right side or a Changelog join side.

## IN, NOT IN, EXISTS, NOT EXISTS

These predicates filter a Stream or Changelog in `WHERE` by a sub-select (a semi join or an anti join):

```sql
SELECT ... FROM relation WHERE column [NOT] IN (subquery)
SELECT ... FROM relation WHERE [NOT] EXISTS (subquery)
```

| Predicate | Returns the records |
|---|---|
| `IN` | whose column value appears in the sub-select's result; the sub-select returns one column |
| `NOT IN` | whose column value does not appear in it |
| `EXISTS` | for which the sub-select returns at least one record |
| `NOT EXISTS` | for which the sub-select returns no record |

Examples:

```sql
SELECT p.userid AS userid, p.pageid AS pageid
FROM pageviews p WITH ('starting.position' = 'earliest')
WHERE p.userid IN (SELECT u.userid
                   FROM users u WITH ('starting.position' = 'earliest')
                   WHERE u.userid = p.userid);

SELECT u.userid AS uid, u.gender
FROM users_log u
WHERE NOT EXISTS (SELECT 1 FROM blocked_users b WHERE b.userid = u.userid);
```

- **Correlation.** The sub-select may reference the outer relation's alias (`b.userid = u.userid`).
- **Combining.** Predicates combine with other conditions in `WHERE` using `AND` and `OR`, and can nest inside other sub-selects.
- **Result type follows the `FROM` relation.**
  - A Stream gives a Stream, which cannot be written into a Changelog.
  - A Changelog gives a Changelog with the same `PRIMARY KEY` columns (under their aliases when the `SELECT` renames them), and every primary-key column is in the `SELECT` list. It cannot be written into a Stream.
  - In the second example the result is a Changelog keyed by `uid`; a later matching `blocked_users` record removes that user from the result.
- **State.** The query keeps the records it has seen from the source and from the sub-select. Bound it with `flink.sql.state.ttl` on the sources ([source-properties](source-properties.md)).
- **Source properties** (starting position and the rest) apply to the sub-select's relations as well.

## UNNEST

Expands an array or map column into rows:

```sql
SELECT u.userid, t.hobby FROM users u CROSS JOIN UNNEST(u.interests) AS t(hobby);
SELECT u.userid, t.k, t.v FROM users u CROSS JOIN UNNEST(u.contactinfo) AS t(k, v);
SELECT u.userid, t.hobby, t.pos FROM users u CROSS JOIN UNNEST(u.interests) WITH ORDINALITY AS t(hobby, pos);
SELECT a.id, t.tag FROM articles a LEFT JOIN UNNEST(a.tags) AS t(tag) ON TRUE;
```

- The alias with a column list is required: one column for an array, two for a map, plus one for `WITH ORDINALITY`.
- `LEFT` keeps rows with an empty collection and needs `ON TRUE`; `WITH ORDINALITY` is `CROSS` only.
- To join the unnested rows with another relation, wrap them in a sub-select that projects `rowtime(u) AS rt`, and name `'timestamp' = 'rt'` on the outer relation.
