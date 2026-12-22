---
name: deltastream-agentic-context
description: "Build live context tables for AI agents in DeltaStream Machina: design, populate, validate, and document continuously updated Managed Tables for real-time agent queries."
---

# Build an agent context pipeline

A **context table** is a Managed Table that streaming queries keep current, so a hosted agent answers by reading it with `query_managed_table` instead of assembling history at question time. The pattern fits data that streams in, and answers that are a function of streamed facts: counts, latest status, windows, joins. This skill works **backward from the questions** the agents will ask to the tables that answer them, to the queries that fill them. It owns those design decisions and delegates the mechanics by name:

| Mechanic | Skill |
|---|---|
| Connect a system (Store) | `deltastream-store` |
| Declare Streams, Changelogs, Managed Tables; sample entities | `deltastream-relations` |
| `INSERT INTO` and Applications; lifecycle | `deltastream-streaming-queries` |
| Assign the reading agent's role | `deltastream-rbac` |

Skills in that table not installed in the client: [install-skills](references/install-skills.md) gives the user the server's install steps.

**Who can run it.** The builder holds and selects `admin` or a custom role with the required Relation, Store, and Query grants: creating Relations, Managed Tables and queries, sampling entities, and reading with `query_managed_table` all need those grants. Reading agents use a custom role with `SELECT` grants and a `Client` member ([agent-doc](references/agent-doc.md)).

**Who approves.** A person driving the session: ask with the `question` tool (batched, recommended answer first, exact DDL or SQL inside the question text). An autonomous run: take every recommended answer and list the assumptions in the final report.

**Cluster-admin escalation:** When a capability requires a cluster administrator (Managed Table storage provisioning errors or a License increase), stop and query `SELECT email, slack, url, note FROM deltastream.sys."admin_contact";` on `query_catalog`. **Done when** the hand-off message names the affected table or query and specific issue or action needed and includes every non-empty `email`, `slack`, `url`, and `note` from `admin_contact` (or states that no admin contact is configured).

## 0. MCP and a Ready Store

Connect to the Host endpoint (`https://<host>/mcp?roleId=<role>`; pass `organization` on every call unless the caller holds a role in only one Organization; `list_organizations` is Host-only) or the target Organization endpoint (`https://<host>/<organization>/mcp?roleId=<role>`). Name one held role via `?roleId=<role>` or the `role` tool argument (the argument wins; a machine uses only an Organization endpoint and may omit its bound role). A statement sent to the wrong tool is rejected with `this statement runs on the <tool> tool`: resend it on the named tool. Call `query_catalog`:

```sql
SELECT name, type, status FROM deltastream.sys."stores";
```

Done when the call succeeds (naming a role) and the Stores that hold the data show `status` = `ready`. No Store fits: use `deltastream-store`, then return.

## 1. Ask what the agents must answer

One batch, in the user's words: the **questions** the agents will be asked (each one a sentence, with an example), the entity each is about (customer, device, order), how fresh the answer must be, the look-back window, and which data feed holds the facts. Ask for a **real feed**.

Done when every question has an entity, a freshness, a window, and a named data source.

## 2. Find and read the data

For each source, list its entities and sample them with the `deltastream-relations` skill (`LIST ENTITIES`, `DESCRIBE ENTITY`, `print_entity` with `fromBeginning: true`). Match each question to the fields that answer it; a question no field can answer goes back to the user.

Done when every question maps to named source fields from a sampled entity, and the unanswerable ones are resolved.

## 3. Choose the table shape for each question

Apply the rules in [table-shapes](references/table-shapes.md): each question gets one table, whose shape (upsert or append), key, columns, freshness column and retention follow from the question. State the rule applied beside each choice.

Done when each question has a table design (name, shape, key, columns, retention) with its rule, and a person agreed or overrode it.

## 4. Declare the Relations and the tables

With `deltastream-relations`:

1. Create each source Relation (Stream, or Changelog for a Kafka topic that carries full state).
2. Create the **first Managed Table now**. The first Managed Table in an Organization can take several minutes while DeltaStream provisions the Managed Store; if it stays `pending` or errors, stop and escalate to your cluster administrator per the escalation rule above to check Managed Table storage provisioning for the Organization.
3. Create the remaining Managed Tables.

Done when every source Relation and every Managed Table shows `state` = `created`.

## 5. Fill the tables

With `deltastream-streaming-queries`, write one `INSERT INTO` per table, named `<table>-feed`. Use an Application when several tables share a source or one intermediate result feeds more than one table; a Managed Table is never a source, so chained stages go through virtual relations. Take the query shape from [table-shapes](references/table-shapes.md).

Done when each table has a query with `current_state` = `running`.

## 6. Prove it with generated data (optional)

A real feed is the proof. When the user wants to exercise the pipeline before or without one, use [demo-data](references/demo-data.md) to generate records with the user-run Python script.

Done when the user declined, or generated records appear in `print_entity` on the source entity.

## 7. Validate through the read path

Run every check in [validation](references/validation.md) with real `query_managed_table` calls: tables and queries healthy, rows arriving, one tested read query per question, upsert reads collapsing to one row per key, answer size.

Done when each question has a passing read query and every check is recorded as passed, or named as unverified.

## 8. Hand over

Write the agent doc from [agent-doc](references/agent-doc.md) (default `agent-context.md` in the working directory): the table catalog, the tested read query for each question, and the dialect rules. Then give the user the access hand-off block from the same reference for their Organization administrator.

Done when the agent doc exists with a tested query per question, and the hand-off block was shown to the user.

Changing a table later means a new table, a new query and a cutover: [schema-change](references/schema-change.md).
