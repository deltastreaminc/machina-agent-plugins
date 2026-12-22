# Built-in functions and row metadata

## Row metadata functions

They read the record, not a column, in `SELECT`, `WHERE`, `GROUP BY`, and join `ON` predicates. With one relation in `FROM` they take no argument; with a join, pass the relation name or alias: `record_key(u)`, `record_timestamp(p)`, `rowtime(p)`.

| Function | Returns |
|---|---|
| `record_timestamp([rel])` | The source message's row timestamp, `BIGINT` epoch milliseconds (always the message timestamp, even when a `'timestamp'` column is set). |
| `record_key([rel])` | The Kafka message key as the Relation's key type, or `NULL` when the Relation defines no key ([row-keys](row-keys.md)). Read a field with `record_key()->userid`. |
| `record_metadata([rel])` | A `STRUCT` of source metadata. Kafka: `topic VARCHAR`, `partition INTEGER`, `offset BIGINT`, `timestamp_type VARCHAR`. Kinesis: `stream`, `partition_key`, `shard_id`, `sequence_number` (all `VARCHAR`). Read `record_metadata()->partition`. |
| `rowtime([rel])` | The record's event time as `TIMESTAMP_LTZ(3)`: the `'timestamp'` column (DDL or `WITH ('timestamp' = ...)`) if set, otherwise the row timestamp. Works in any `TIMESTAMP_LTZ` expression (`EXTRACT`, `DATE_FORMAT`, comparisons with `TO_TIMESTAMP_LTZ`) and in interval-join `ON` bounds. |

`rowtime()` rules:

- **Direct sources only**: call `rowtime()` on a Stream or Changelog read directly in `FROM`. To carry event time out of a sub-query or CTE, call `rowtime() AS ts` unchanged inside it; an outer `OVER` can then `ORDER BY ts`, and an outer window or join uses it via `WITH ('timestamp' = 'ts')`.
- **Unchanged to stay event time**: any expression over `rowtime()` (`CAST(...)`, `rowtime() + INTERVAL ...`, `MAX(rowtime())`) returns a regular timestamp that cannot be used as event time.
- **At most one event-time column in output**: when projecting `rowtime()` from multiple join sides, cast all but one (`CAST(rowtime(u) AS TIMESTAMP_LTZ(3))`) — otherwise job generation fails with `more than one rowtime attribute column`.
- **Where it is rejected**: `OVER` `ORDER BY`, anywhere inside `MATCH_RECOGNIZE` (`ORDER BY`, `MEASURES`, `DEFINE`), and `rowtime(DISTINCT ...)`. For `ORDER BY` in `OVER` or `MATCH_RECOGNIZE`, use the source's `'timestamp'` column if set, otherwise `record_timestamp()`, or (for `OVER`) a `rowtime() AS ts` column projected from a sub-query.

```sql
SELECT record_key()->userid AS uid, record_metadata()->partition AS part, rowtime() AS event_time, record_timestamp() AS row_ts, pageid
FROM "analytics"."public"."pageviews" WITH ('timestamp' = 'viewtime');
```

## Accessors and constructors

Array `col[1]` (one-based); map `col['key']`; struct `col->field`. Build values with `ARRAY[a, b]`, `MAP[k := v]` (note `:=`), `STRUCT(a, b)` (two or more expressions), `CAST(x AS type)`, `TRY_CAST(x AS type)` (NULL when it fails).

## Time units

Event-time columns of type `BIGINT` are epoch **milliseconds**. `UNIX_TIMESTAMP()` and `FROM_UNIXTIME(n[, fmt])` use epoch **seconds**. `TO_TIMESTAMP_LTZ(n, 3)` reads milliseconds and `TO_TIMESTAMP_LTZ(n, 0)` seconds. `DS_TOEPOCH(ts_ltz)` returns epoch milliseconds.

## By category

- **Aggregate**: `COUNT([DISTINCT] x)`, `COUNT(*)`, `SUM`, `AVG`, `MIN`, `MAX`, `STDDEV_POP`, `STDDEV_SAMP`, `VAR_POP`, `VAR_SAMP`, `VARIANCE`, `FIRST_VALUE`, `LAST_VALUE`, `LISTAGG(x[, sep])`. `DS_LAG_<TYPE>(value, n)` returns the value n rows back (NULL if none; `value` is non-null; `<TYPE>` is one of `BIGINT, BOOL, BYTES, DATE, DOUBLE, FLOAT, INT, SMALLINT, TIME, TIMESTAMP, TIMESTAMP_LTZ, TINYINT, VARCHAR`). Use it in `GROUP BY`, window aggregations, or `OVER (PARTITION BY ... ORDER BY record_timestamp() ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)`.
- **Arithmetic**: `+ - * / %`, `POWER`, `ABS`, `SQRT`, `EXP`, `LN`, `LOG10`, `LOG2`, `LOG(n[, base])`, `CEIL`, `FLOOR`, `ROUND(n, d)`, `TRUNCATE(n[, d])`, `SIGN`, trigonometry (`SIN COS TAN COT ASIN ACOS ATAN ATAN2 SINH COSH TANH DEGREES RADIANS`), `PI()`, `E()`, `RAND([seed])`, `RAND_INTEGER([seed,] bound)`, `UUID()`, `BIN`, `HEX`.
- **Comparison and logic**: `= <> > >= < <=`, `IS [NOT] NULL`, `IS [NOT] DISTINCT FROM`, `[NOT] BETWEEN`, `[NOT] LIKE`, `[NOT] IN (list)`, `AND`, `OR`, `NOT`.
- **Conditional**: `CASE WHEN ... THEN ... ELSE ... END`, `CASE x WHEN ...`, `NULLIF`, `COALESCE`, `IF(cond, a, b)`, `IFNULL(x, default)`, `GREATEST`, `LEAST`, `IS_ALPHA`, `IS_DECIMAL`, `IS_DIGIT`.
- **String**: `||`, `CONCAT`, `CONCAT_WS`, `CHAR_LENGTH`, `UPPER`, `LOWER`, `INITCAP`, `TRIM([BOTH|LEADING|TRAILING] x FROM y)`, `LTRIM`, `RTRIM`, `LPAD`, `RPAD`, `SUBSTRING(s FROM i [FOR n])`, `SUBSTR`, `LEFT`, `RIGHT`, `REPLACE`, `REGEXP_REPLACE`, `REGEXP_EXTRACT(s, re[, group])`, `REGEXP`, `POSITION(a IN b)`, `INSTR`, `LOCATE`, `OVERLAY`, `REPEAT`, `REVERSE`, `ASCII`, `CHR`, `SPLIT_INDEX(s, delim, idx)` (zero-based), `STR_TO_MAP(s[, pairDelim, kvDelim])`, `PARSE_URL(url, part[, key])`, `FROM_BASE64`, `TO_BASE64`, `ENCODE`, `DECODE`.
- **Temporal**: `DATE 'yyyy-MM-dd'`, `TIME 'HH:mm:ss'`, `NOW()`, `CURRENT_ROW_TIMESTAMP()`, `EXTRACT(unit FROM t)`, `YEAR`, `QUARTER`, `MONTH`, `WEEK`, `DAYOFYEAR`, `DAYOFMONTH`, `DAYOFWEEK`, `HOUR`, `MINUTE`, `SECOND`, `FLOOR(t TO unit)`, `CEIL(t TO unit)`, `CONVERT_TZ(s, fromTz, toTz)`, `TO_DATE(s[, fmt])`, `TO_TIMESTAMP(s[, fmt])`, `UNIX_TIMESTAMP`, `FROM_UNIXTIME`, `TO_TIMESTAMP_LTZ`, `DS_TOEPOCH`.
- **Hash**: `MD5`, `SHA1`, `SHA224`, `SHA256`, `SHA384`, `SHA512`, `SHA2(s, bits)`, `DS_HASHUUID(s)`.
- **JSON**: `JSON_VALUE(json, path [RETURNING type] [NULL|ERROR|DEFAULT x ON EMPTY] [... ON ERROR])`, `JSON_QUERY(json, path [WITH [CONDITIONAL|UNCONDITIONAL] ARRAY WRAPPER] ...)`, `DS_JSON_MAP(json)` giving `MAP<VARCHAR, VARCHAR>`.
- **Collections**: `CARDINALITY(array)`, `UNNEST` ([set-ops-and-subqueries](set-ops-and-subqueries.md)).
- **Decision models**: `ds_decision_classify(message, key, spec)`, `ds_decision_state(message, key, spec)` ([decision-models](decision-models.md)).
- **Pattern matching only**: `FIRST(var.col[, n])`, `LAST(var.col[, n])` ([match-recognize](match-recognize.md)).

A user-defined function is called like a built-in once it is a Ready Function in the Organization (resolved by lowercase name). Create it with [user-defined-functions](user-defined-functions.md); a function that reads secrets takes them as described in [workload-secrets](workload-secrets.md).
