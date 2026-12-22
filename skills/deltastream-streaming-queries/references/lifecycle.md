# Query lifecycle: identity, state, terminate, restart, resume

## Identity

Every query has a stable `id` (UUID assigned when the query is created), a `name` (the `query.name` you set), and a `version` (a Unix timestamp in seconds assigned when the query is planned). Address a query by its UUID or by `<name>:<version>`; a bare name is not an address. These statements run on `query_catalog`.

```sql
SELECT id, name, version, type, intended_state, current_state, health_status, health_reason, status, status_message, sql
FROM deltastream.sys."queries" WHERE name = '<name>';
LIST QUERIES;
DESCRIBE QUERY <name>:<version>;
```

`LIST QUERIES WITH ('all');` adds terminated queries that are still retained. `current_state`: `running`; `suspended` (paused for an expired Organization license; auto-resumes on renewal); `rescheduled` (starting or recovering); `errored` (see `status_message`); `terminated`. `type` is `query` or `application`. `status` (`ready`, `pending`, `error`) and `status_message` are NULL for retained terminated queries. A name reused after termination gets a new version.

A query the License blocks has `status` `error` and a `status_message` starting `LicenseLimit:`; read it with `SELECT name, current_state, status_message FROM deltastream.sys."queries";`. Free capacity or follow **Escalation** in `SKILL.md` to ask your cluster administrator for a License with a higher limit. A running query whose change is held shows `ready` with `LicenseLimit: ... refused: ...`; wait; it clears when capacity is freed or a License is installed.

## Event history

Inspect recent **Query event** records (`created`, `relation_wait`, `starting`, `running`, `rescheduled`, `terminate_requested`, `pause_requested`, `paused`, `scale_requested`, `scale_completed`, `scale_not_applied`, `scaling_limited` for **Scaling saturation**, `oom_at_ceiling`, `rollback`, `restart_requested`, `errored`, `terminated`) for active queries via `query_catalog` (archived on termination):

```sql
SELECT query_name, generation, event_type, message, created_at
FROM deltastream.sys."query_events"
WHERE query_name = '<name>'
ORDER BY created_at DESC LIMIT 20;
```

## Dependency change restarts

When a running `StreamingQuery` depends on a user **Store**, a **SchemaRegistry**, a **Connection** (via a Trigger sink), a **WorkloadSecret**, or a **FunctionSource**, updating the Store, SchemaRegistry (including changing a `KafkaStore`'s `spec.schemaRegistryRef`), or Connection configuration, rotating the backing Credential for a Store, SchemaRegistry, Connection, or WorkloadSecret, or accepting a new FunctionSource artifact automatically restarts the running query through a savepoint with the refreshed credentials and dependencies once the dependency is Ready. No manual `RESTART QUERY` or `TERMINATE QUERY` is required.

For a `Failed` (`errored`) query, running `RESTART QUERY` (administrative restart) or applying a runtime parameter update refreshes all Ready pinned dependencies when starting the replacement workload.

## Terminate

Run it on `drop_resource`.

```sql
TERMINATE QUERY <uuid>;
TERMINATE QUERY <name>:<version>;
```

Termination stops the job and keeps the sink and its data. It takes a savepoint while the job is reachable; otherwise it falls back to a checkpoint or retains nothing, and the query cannot be resumed. Done when `current_state` is `terminated`.

## Restart

Run it on `modify_resource`.

```sql
RESTART QUERY <uuid>;
```

Only a query whose `current_state` is `errored` restarts; it continues from its latest checkpoint. A terminated query does not restart: start a new query, optionally resuming.

## Resume from a terminated query

A terminated query is recorded in query history and may retain a savepoint, a checkpoint, or nothing. Backups and Restores are managed by your cluster administrator (follow **Escalation** in `SKILL.md` if you need a Backup or Restore).

A new query can continue from where a terminated query stopped, with its state:

```sql
INSERT INTO "analytics"."public"."orders-enriched"
SELECT ... FROM "analytics"."public"."orders"
QUERY WITH ('query.name' = 'orders-enriched-v2', 'resume.from.query.id' = '<uuid of the terminated query>');
```

A resume needs `OPERATE` on the retained query, or the Owner role of that query (the role that declared it, `admin` when it has none), in addition to `CREATE`; any other role is refused before anything is created.

For an Application, put the properties in `END APPLICATION WITH ('query.name' = '...', 'resume.from.query.id' = '...');`. `resume.from.query.id` is the only resume property.

**Preconditions, checked before submitting:**

1. **The old query is terminated, and its history is retained.** `SELECT current_state, sql FROM deltastream.sys."queries" WHERE id = '<uuid>';` returns `terminated`, and `LIST QUERIES WITH ('all');` lists it. Terminate it first when it is not.
2. **The new SQL equals the old SQL.** Compare the new statement with the old query's `sql` column. A different statement may lose state: tell the user exactly what differs and have them confirm before submitting (a person decides; an autonomous run keeps the SQL identical, or reports the difference). Changing only `query.name` is the one expected difference.

A rejected resume stops the run: report the diagnostic and let the user decide. Resubmitting without `resume.from.query.id` starts a new query from the sources' starting positions and loses the old state, so only the user chooses that.

Do not set `starting.position` on the sources of a resumed query: it continues from its saved state. Done when the new query reaches `running` (step 6 of `SKILL.md`).
