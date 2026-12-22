# Read the catalog

`query_catalog` reads Organization state through system-table `SELECT` and the `LIST`, `DESCRIBE` and `SHOW` shorthands. Role and Grant listings read Organization role data instead. One statement per call; every result is scoped to the connected Organization.

## System tables

Select from `deltastream.sys."<table>"`. Every table but `license`, `features`, and `admin_contact` has an `organization` column.

| Table | One row per | Key columns |
|---|---|---|
| `stores` | Store | `name`, `type`, `uris`, `has_credentials`, `details`, `status`, `status_message` |
| `connections` | Connection | `name`, `type`, `url`, `auth_method`, `auth_header_name`, `has_credentials`, `status`, `status_message`, `marked_for_deletion`, `created_at` |
| `relations` | Relation (including Triggers: `relation_type = 'trigger'`, no `sys.triggers`) | `database_name`, `schema_name`, `name`, `relation_type`, `store_name`, `store_type`, `connection_name`, `state`, `error_messages`, `properties`, `entity_path` |
| `relation_columns` | Relation column | `relation_name`, `database_name`, `schema_name`, `name`, `type`, `nullable` |
| `databases`, `schemas` | database, schema | `name` (`schemas` adds `database_name`) |
| `queries` | streaming query | `id`, `name`, `version`, `type`, `current_state`, `intended_state`, `status`, `status_message` |
| `query_events` | Query event (recent lifecycle or scaling event for active queries) | `organization`, `query_name`, `query_id`, `generation`, `event_type`, `message`, `created_at` |
| `schema_registries` | Schema Registry | `name`, `type`, `uris`, `status`, `status_message` |
| `functions` | Function | `name`, `signature`, `class_name`, `function_source_name`, `status`, `status_message` |
| `function_sources` | Function Source | `name`, `uri`, `status`, `status_message` |
| `secrets` | WorkloadSecret | `name`, `type`, `secret_name`, `secret_key`, `status`, `status_message` |
| `license` | the installation (or Organization in multi-tenant mode) | `tier`, `expires_at`, and a `_limit` and `_used` pair per quota |
| `features` | enabled capability flag (installation-wide) | `name`, `enabled` |
| `admin_contact` | cluster administrator contact (installation-wide; 0 rows when unset, 1 row when configured) | `email`, `slack`, `url`, `note` |

Discover the columns of a table before relying on them:

```sql
SELECT * FROM deltastream.sys."stores" LIMIT 1;
```

Done when the columns the query needs appear in that result.

`SELECT` takes one flat statement over named system tables, combined with inner, left or full-keyword joins instead of subqueries, CTEs or `UNION`, plus `WHERE`, `GROUP BY`, `HAVING`, `ORDER BY`, `LIMIT`, `OFFSET`, and an allow-listed set of functions. `databases` and `schemas` list only those that contain a Relation.

## Status vocabulary

`status` is `ready`, `error` or `pending`. A Relation reports `state` (`created` when ready, `errored` on failure) with `error_messages`; a query reports `current_state` (`running`, `terminated`, `errored`, `rescheduled`) beside its `status`. Read `status_message` first: it holds the reason when the row is not ready.

## Shorthands

| Statement | Reads |
|---|---|
| `LIST STORES;`, `LIST CONNECTIONS;` | `stores`, `connections` |
| `LIST DATABASES;`, `LIST SCHEMAS [IN DATABASE "<db>"];` | `databases`, `schemas` |
| `LIST RELATIONS\|STREAMS\|CHANGELOGS\|TABLES\|MANAGED TABLES\|TRIGGERS [IN SCHEMA "<db>"."<schema>"];` | `relations` |
| `LIST QUERIES;`, `DESCRIBE QUERY <name>:<version>;` | `queries` |
| `LIST FUNCTIONS;`, `LIST FUNCTION_SOURCES;`, `LIST SECRETS;`, `LIST SCHEMA_REGISTRIES;` | the table of that name |
| `DESCRIBE STORE "<store>";`, `DESCRIBE CONNECTION "<name>";`, `DESCRIBE RELATION\|TRIGGER "<db>"."<schema>"."<name>";` | one row |
| `DESCRIBE STREAM\|CHANGELOG\|TABLE\|MANAGED TABLE COLUMNS "<db>"."<schema>"."<name>";` | `relation_columns` |
| `DESCRIBE FUNCTION <name>;`, `DESCRIBE FUNCTION_SOURCE "<name>";`, `DESCRIBE SECRET "<name>";` | one row |

- `COLUMNS` comes before the name.
- `LIST` and `SHOW` are interchangeable for every list, including Stores and Entities.
- `LIST ROLES;`, `SHOW GRANTS TO ROLE "<role>";` and `SHOW GRANTS ON <kind> <name>;` list Organization roles and visible Grants. Grant rows include status and policy revision.
- Entities have their own statements: [sampling](sampling.md).
- `license`, `features`, and `admin_contact` have no shorthand: read them with `SELECT`.
