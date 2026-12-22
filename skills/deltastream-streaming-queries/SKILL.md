---
name: deltastream-streaming-queries
description: "Run continuous streaming SQL in DeltaStream Machina: build real-time alerts, webhook triggers, live context feeds, and hosted Flink stream processing pipelines with INSERT INTO or Applications, debug, restart, terminate, or export Terraform."
---

# Launch a streaming query

A **streaming query** reads one or more source Relations continuously and writes the result into a sink Relation. Two forms run through `create_resource`: one `INSERT INTO`, or one **Application** (several `INSERT INTO` statements and virtual relations that run as one job and share their sources).

**Who approves.** A person driving the session: ask with the `question` tool (open questions batched in one call, recommended answer first, the full SQL inside the question text) and submit after approval. An autonomous run: take every recommended answer, submit, and list the assumptions in the final report.

## 0. MCP, and every Relation exists and is Ready

Connect to the Host endpoint (`https://<host>/mcp?roleId=<role>`; pass `organization` on every call unless the caller holds a role in only one Organization; `list_organizations` is Host-only) or the target Organization endpoint (`https://<host>/<organization>/mcp?roleId=<role>`). Name one held role via `?roleId=<role>` or the `role` tool argument (the argument wins; a machine uses only an Organization endpoint and may omit its bound role; `LIST` and `SHOW` are interchangeable). Call `query_catalog` to list the Relations the query touches:

```sql
SELECT database_name, schema_name, name, relation_type, state, store_type, connection_name
FROM deltastream.sys."relations" WHERE name IN ('<source>', '<sink>');
```

Done when the call succeeds (naming a role) and **every source and sink Relation has `state` = `created`**. A missing Relation: use the `deltastream-relations` skill to create it, then return here. Check the roles: ClickHouse, Snowflake, Databricks, and Trigger Relations are sinks only; Oracle, Salesforce and Iceberg Unity are sources only.

## 1. Choose the shape

| You want | Form |
|---|---|
| One result written to one sink | `INSERT INTO` |
| Several queries that share a source, or an intermediate result reused by more than one sink | Application: [application](references/application.md) |

Done when the shape is fixed and the sink Relation's type fits the result: a Stream source without aggregation gives a Stream result, a Changelog source gives a Changelog result, a `GROUP BY` aggregation gives a Changelog result, and the sink Relation has the result's type. Column count, order and types of the `SELECT` equal the sink's (`DESCRIBE <TYPE> COLUMNS "<db>"."<schema>"."<sink>";`). For a **Trigger** sink (`relation_type = 'trigger'`, schema-less): standalone `CREATE TRIGGER ... AS SELECT` (CTRAS) is not supported — declare the Trigger first in `deltastream-relations`, then write append-only Stream rows into it with `INSERT INTO "<db>"."<schema>"."<trigger>" SELECT ...` (Triggers are rejected as sources, rejected for Changelog inputs, and rejected inside Applications).

## 2. Design the SELECT

Read the reference for each capability the query needs; every one holds the syntax, the constraints, and a working example:

- Join two or more Relations: [joins](references/joins.md)
- Windows, `GROUP BY`, `OVER`, top-N, deduplication, `DISTINCT`: [windows-and-aggregation](references/windows-and-aggregation.md)
- Pattern detection with `MATCH_RECOGNIZE`: [match-recognize](references/match-recognize.md)
- `UNION`/`INTERSECT`/`EXCEPT`, CTEs, sub-selects, `IN`/`EXISTS`, `UNNEST`: [set-ops-and-subqueries](references/set-ops-and-subqueries.md)
- Built-in functions and row metadata (`record_key()`, `record_metadata()`, `record_timestamp()`, `rowtime()`): [functions](references/functions.md)
- Classify stream records with decision models (`ds_decision_classify`, `ds_decision_state`, masking, HPKE encrypted records): [decision-models](references/decision-models.md)
- Row keys: [row-keys](references/row-keys.md)
- User-defined functions: [user-defined-functions](references/user-defined-functions.md); WorkloadSecrets for functions: [workload-secrets](references/workload-secrets.md)

Rules every statement follows:

- Every relation is fully qualified `"database"."schema"."name"`; only a CTE name is bare. Database, schema, relation and query names are DNS-1123 labels (lowercase letters, digits, `-`).
- No comments, and exactly one statement per call (`BEGIN APPLICATION ... END APPLICATION;` counts as one).
- Alias a column the sink must receive under the sink's column name.

Done when the SELECT's output columns equal the sink's columns from step 1.

## 3. Source and sink properties

- A source relation takes a `WITH (...)` right after it in `FROM`, `JOIN`, a window call or a `MATCH_RECOGNIZE` alias: starting position, event-time column, lateness, idle timeout, error handling, CDC options. See [source-properties](references/source-properties.md).
- The sink takes `INSERT INTO "<db>"."<schema>"."<sink>" WITH (...)` only for the few properties in [sink-properties](references/sink-properties.md). Every other sink setting (topic, format, key, partitions, producer settings, table coordinates) lives in the sink Relation's DDL: `deltastream-relations`.

Done when every source that needs a start position, timestamp column or CDC option carries it, and each property is in the clause its reference names.

## 4. Name the query

Append `QUERY WITH ('query.name' = '<name>')` after the SELECT (for an Application, `END APPLICATION WITH ('query.name' = '<name>');`). The name is a DNS-1123 label. It makes a retry safe: a second submission under an active name is rejected, where an unnamed one starts a duplicate. To continue from a terminated query, also add `resume.from.query.id`: [lifecycle](references/lifecycle.md).

Done when the statement ends with `QUERY WITH` carrying a unique `query.name`, and a person approved the full SQL.

## 5. Submit and read the result

Call `create_resource` with `statement` (`INSERT INTO <relation>` starts a streaming query that writes continuously to its sink, and `BEGIN APPLICATION ... END APPLICATION` runs on it; `INSERT INTO ENTITY` writes one record on `write_entity`). A statement sent to the wrong tool is rejected with `this statement runs on the <tool> tool`: resend it on the named tool. It waits up to 50 s for planning and returns one row:

| `outcome` | Meaning | Next |
|---|---|---|
| `accepted` | Planned; the query is starting, not yet running. | Step 6. |
| `rejected` | The planner refused; `diagnostic` says why and nothing runs. | [diagnostics](references/diagnostics.md), fix, submit again. |
| `pending` | Planning has not finished. | Step 6; resubmit only after finding no query under the name. |

The call runs as the selected role (`CREATE` on queries, plus `OPERATE` or ownership for `resume.from.query.id`; every read source needs `SELECT`, every sink `INSERT`, and every user Function/Secret `SELECT`). For planning authorization rules and transitive Store/SchemaRegistry access, see [diagnostics](references/diagnostics.md).

The row's `name` is an internal object name. Read the real identity from the system table.

## 6. Verify it runs

```sql
SELECT id, name, version, type, intended_state, current_state, health_status, health_reason, status, status_message
FROM deltastream.sys."queries" WHERE name = '<name>';
```

`status` is `ready`, `error` or `pending`; read `status_message` first when it is not `ready`. Read it with `query_catalog` and repeat until `current_state` is `running`. `rescheduled` means starting or recovering; `suspended` means paused for an expired Organization license (resumes automatically on renewal); `errored` says why in `status_message`. A `status_message` starting `LicenseLimit:` is a License block: free capacity or follow **Escalation** to ask your cluster administrator for a License with a higher limit. Keep `id` (UUID) and `version`: they address the query afterwards (`<name>:<version>` or `<id>`).

Done when `current_state` = `running` and `health_status` is healthy. For `errored`, [lifecycle](references/lifecycle.md) covers restart and diagnosis.

## 7. Terminate, restart, resume

[lifecycle](references/lifecycle.md): `TERMINATE QUERY` (`drop_resource`), `RESTART QUERY` (`modify_resource`), and continuing from a terminated query with `resume.from.query.id`.

## 8. Export to Terraform

Call `export_resource` (`admin`-only) to export the Organization's live resources as Terraform HCL with `import` blocks. Only live queries are exported (terminated `QueryHistory` records and `resume` settings are omitted), and any exported Relation referenced in a query's SQL is interpolated by its computed `qualified_name`.

## Escalation

When a task requires cluster-administrator action (such as a `LicenseLimit:` block, Backup or Restore, disabled Credential writes, storage access, or artifact drift), query `query_catalog`:

```sql
SELECT email, slack, url, note FROM deltastream.sys."admin_contact";
```

**Done when** the hand-off message names the blocked request and includes any non-empty `email`, `slack`, `url`, and `note` fields, or states no admin contact is configured.
