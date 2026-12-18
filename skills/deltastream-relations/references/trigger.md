# Trigger

A **Trigger** is a schema-less, write-only persistent Relation backed by a Ready **Connection** rather than a Store. StreamingQueries write append-only rows into a Trigger with `INSERT INTO`, delivering each row as JSON over HTTPS with the Connection's authentication header and an `X-DeltaStream-Trigger` header. Triggers are available on all tiers (not gated by License).

> **Standalone `CREATE TRIGGER ... AS SELECT` (CTRAS) is not supported.**
> Machina rejects `CREATE TRIGGER ... AS SELECT` (just like CSAS and CTAS). Always declare the Trigger first with `CREATE TRIGGER` (`create_resource`), then attach one or more continuous pipelines with `INSERT INTO <db>.<schema>.<trigger> SELECT ...` (see the `deltastream-streaming-queries` skill).

## Prerequisites

1. A Ready `Connection` in the same Organization. Check with `query_catalog`:
   ```sql
   SELECT name, type, url, auth_method, status, status_message
   FROM deltastream.sys."connections";
   ```
   If no Connection exists, invoke the `deltastream-store` skill to create one (using `<credential-name>/<key>` Secret references for authentication — never inline plaintext credentials).
2. The active role holds `CREATE` on `Relation` and `VIEW` on the referenced `Connection` (or is `admin`).

## Create a Trigger (`create_resource`)

Pass `databaseName` and `schemaName`, and **omit `storeName`** (supplying `storeName` for `CREATE TRIGGER` is rejected). One statement, semicolon-terminated:

```sql
CREATE TRIGGER "alerts"
WITH (
  'connection' = 'webhook-ep',
  'path' = '/alerts'
);
```

You may also qualify the name as `"<database>"."<schema>"."<name>"` as long as it matches `databaseName` and `schemaName`:

```sql
CREATE TRIGGER "analytics"."public"."alerts"
WITH (
  'connection' = 'webhook-ep',
  'path' = '/alerts'
);
```

| Property | Required | Meaning |
|---|---|---|
| `'connection'` | Yes | Name of a Ready `Connection` in the same Organization. |
| `'path'` | No | Relative URL path appended to the Connection's base `url` (for example `'/alerts'`). |

- A Trigger declares **no column list** and creates no external Store Entity.
- It reserves its three-part `(database, schema, name)` Logical name in the same namespace as Streams, Changelogs, Table Relations, and Managed Tables, so names cannot collide.
- A Trigger is immutable: change it by `DROP TRIGGER` and `CREATE TRIGGER`.

## Inspect Triggers (`query_catalog`)

Triggers are stored in `deltastream.sys."relations"` with `relation_type = 'trigger'` and `connection_name` populated (`store_name` and `store_type` are `NULL`, and `relation_columns` has zero rows). There is **no** `deltastream.sys."triggers"` table.

```sql
LIST TRIGGERS;
SHOW TRIGGERS;
DESCRIBE TRIGGER "analytics"."public"."alerts";

SELECT database_name, schema_name, name, relation_type, connection_name, state, error_messages
FROM deltastream.sys."relations"
WHERE relation_type = 'trigger';
```

## Write rows to a Trigger (`deltastream-streaming-queries`)

Attach one or more `StreamingQuery` pipelines with `INSERT INTO` (`create_resource`):

```sql
INSERT INTO "analytics"."public"."alerts"
SELECT order_id, total_amount, customer_id
FROM "analytics"."public"."orders"
WHERE total_amount > 10000
QUERY WITH ('query.name' = 'high-value-order-alerts');
```

- **Write-only, append-only sink:** Triggers are rejected as query sources (`FROM <trigger>`), rejected for Changelog inputs (such as `GROUP BY` aggregations or Changelog sources), and rejected inside `BEGIN APPLICATION ... END APPLICATION` statements.
- **Automatic dependency restart:** Updating the backing Connection's URL or rotating its backing Credential automatically restarts every running `StreamingQuery` writing to the Trigger through a savepoint with the refreshed credentials.

## RBAC

- Creating a Trigger requires `CREATE` on `Relation` plus `VIEW` on the referenced `Connection`.
- `GRANT SELECT` on a Trigger Relation is **rejected** because Triggers are write-only. `VIEW`, `INSERT`, and `OWNERSHIP` grants work normally (`GRANT INSERT ON RELATION "analytics"."public"."alerts" TO ROLE "<role>";`).

## Drop a Trigger (`drop_resource`)

```sql
DROP TRIGGER "analytics"."public"."alerts";
```

**Referential deletion guard:** `DROP TRIGGER` is blocked at admission while any non-terminating planned `StreamingQuery` references the Trigger (there is no cascade-stop). Terminate referencing queries first (`TERMINATE QUERY ...`), then drop the Trigger.
