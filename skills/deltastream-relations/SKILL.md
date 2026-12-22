---
name: deltastream-relations
description: "Define data Relations and real-time triggers in DeltaStream Machina: declare Streams, Changelogs, Tables, Managed Tables, and outbound webhook Triggers over Kafka, Kinesis, CDC, or databases, sample entities, drop Relations, or export Terraform."
---

# Define a Relation

A **Relation** is a named, typed view of one entity in a Store (a Kafka topic, a database table, a folder of S3 files). One DDL statement through `create_resource` declares it, and creates the backing topic or table when the Store can. The DDL moves no data. The Organization's `admin` role allows every operation; any other role needs explicit grants (such as Relation `CREATE` to declare a Relation, or `VIEW` to list and describe). Entity operations (`LIST ENTITIES`, `DESCRIBE ENTITY`, `print_entity`) require `admin` or a role with the required Store/entity grants. For planning RBAC, role immutability, and permission errors, see [diagnostics](references/diagnostics.md).

**Who approves.** A person driving the session: ask with the `question` tool (open questions batched in one call, recommended answer first, the full DDL inside the question text) and send the DDL after they approve it. An autonomous run: take every recommended answer, send the DDL, and list the assumptions in the final report.

**Cluster-admin escalation:** When a capability requires a cluster administrator (Managed Table storage provisioning errors, Backups, or a License increase), stop and query `SELECT email, slack, url, note FROM deltastream.sys."admin_contact";` on `query_catalog`. **Done when** the hand-off message names the Relation and specific issue or action needed and includes every non-empty `email`, `slack`, `url`, and `note` from `admin_contact` (or states that no admin contact is configured).

## 0. MCP and a ready Store

Connect to the Host endpoint (`https://<host>/mcp?roleId=<role>`; pass `organization` on every call unless the caller holds a role in only one Organization; `list_organizations` is Host-only) or the target Organization endpoint (`https://<host>/<organization>/mcp?roleId=<role>`). Name one held role via `?roleId=<role>` or the `role` tool argument (the argument wins; a machine uses only an Organization endpoint and may omit its bound role; `LIST` and `SHOW` are interchangeable). Call `query_catalog`:

```sql
SELECT name, type, status FROM deltastream.sys."stores";
```

Done when the call succeeds (naming a role) and the Store has `status` = `ready`. A missing Store: use the `deltastream-store` skill. A tool error: stop and report it.

## 1. Choose type, Store, reference

| You want | Statement | Store types |
|---|---|---|
| Append-only records | `CREATE STREAM` | Kafka, Kinesis, S3, Iceberg, Unity, and CDC from PostgreSQL, Oracle, MongoDB; Salesforce |
| Keyed records, latest per key wins | `CREATE CHANGELOG` | same as Stream |
| A table to look up or write into | `CREATE TABLE` | PostgreSQL, ClickHouse, Snowflake, Databricks, Iceberg Glue, Iceberg REST, S3, MongoDB |
| A table DeltaStream hosts | `CREATE MANAGED TABLE` | [managed-table](references/managed-table.md) (no Store) |
| Outbound HTTP webhook sink (schema-less, write-only) | `CREATE TRIGGER` | [trigger](references/trigger.md) (backed by a Connection, no Store; standalone `CREATE TRIGGER ... AS SELECT` is not supported) |

Read the Store's reference now; it holds the required WITH properties, the allowed `value.format`, and the Store's role (ClickHouse, Snowflake, Databricks are sink-only; Oracle and Salesforce are source-only).

[kafka](references/kafka.md) (Kafka, Confluent, Redpanda, WarpStream) · [kinesis](references/kinesis.md) · [s3](references/s3.md) · [postgresql-sink](references/postgresql-sink.md) (Table) · [postgresql-cdc](references/postgresql-cdc.md) (CDC Stream) · [clickhouse](references/clickhouse.md) · [snowflake](references/snowflake.md) · [databricks](references/databricks.md) · [iceberg-glue](references/iceberg-glue.md) · [iceberg-rest](references/iceberg-rest.md) · [iceberg-unity](references/iceberg-unity.md) · [mongodb](references/mongodb.md) · [oracle](references/oracle.md) · [salesforce](references/salesforce.md)

To read system tables or use `LIST`, `DESCRIBE`, `SHOW`: [catalog](references/catalog.md). To query Managed Tables or `deltastream.sys.*` System tables from standard PostgreSQL clients (`psql`, `pgx`, `psycopg`) without the 128 KiB MCP cap: [postgres-endpoint](references/postgres-endpoint.md). To create or drop a topic, stream, database or schema in a Store: [entities](references/entities.md). To inspect or sample Store entities (`LIST ENTITIES`, `DESCRIBE ENTITY`, `print_entity`): read [sampling](references/sampling.md) before calling `print_entity`.

Done when type, Store, and the Store's reference are fixed and the type is one the Store supports.

## 2. Database, schema, name

```sql
LIST DATABASES;
LIST SCHEMAS IN DATABASE "<database>";
SELECT name, relation_type, state FROM deltastream.sys."relations"
WHERE database_name = '<database>' AND schema_name = '<schema>' AND name = '<name>';
```

Database, schema, Store and Relation names are DNS-1123 labels: 1-63 lowercase letters, digits, `-`, starting and ending alphanumeric. Name the relation accordingly.

Done when the database and schema exist and the final query returns no row. A row means the name is taken: choose another, or `DROP` the old Relation (step 6) when the user is replacing it.

## 3. Sample the entity

Skip for a Table the DDL creates, a Managed Table, and a Trigger (schema-less). Read [sampling](references/sampling.md) before calling `print_entity`: run `LIST ENTITIES`, `DESCRIBE ENTITY`, `print_entity`, then derive columns, key, timestamp and format. A topic or stream that does not exist yet has nothing to sample: design the columns with the user.

Done when every column has a type, the key and timestamp are chosen (or consciously absent), and what the sample could not show (optional fields, nullability) is stated. A person approves the column list; an autonomous run keeps columns nullable and reports it.

## 4. Build the DDL

One statement, semicolon-terminated, relation name double-quoted:

```sql
CREATE STREAM "pageviews" (viewtime BIGINT, userid VARCHAR, pageid VARCHAR)
WITH ('topic' = 'pageviews', 'value.format' = 'json', 'timestamp' = 'viewtime');

CREATE CHANGELOG "users" (userid VARCHAR, region VARCHAR, PRIMARY KEY (userid))
WITH ('topic' = 'users', 'value.format' = 'json');
```

- The database, schema and Store come from the tool arguments `databaseName`, `schemaName`, `storeName`; the statement carries the bare name.
- Type names and coercion rules: [types](references/types.md). Quote names with capitals or reserved words.
- WITH keys are quoted strings; values are quoted strings or bare numbers and booleans.
- A Changelog declares `PRIMARY KEY (col, ...)` over its columns.
- `topic` defaults to the lowercase relation name; give it explicitly for a case-sensitive entity.
- Credentials live on the Store; the DDL holds none.
- A Relation is immutable: change it by `DROP` and `CREATE`.

Done when the statement carries every property its Store's reference marks required, and (for a person) they approved it.

## 5. Run and verify

Call `create_resource` with `databaseName`, `schemaName`, `storeName` (omitted for `CREATE MANAGED TABLE` and `CREATE TRIGGER`) and `statement`. A statement sent to the wrong tool is rejected with `this statement runs on the <tool> tool`: resend it on the named tool. It waits up to 50 s and returns one row:

If the Relation is being deleted, wait for deletion to finish before retrying. If it was deleted while the call waited, retry the declaration.

| `outcome` | Meaning | Next |
|---|---|---|
| `ready` | Created. | Verify. |
| `pending` | Still creating, or the Store is not ready. | Run the `DESCRIBE` the row names until `state` = `created`; recheck the Store (step 0). |
| `rejected` | The planner refused; `diagnostic` says why and nothing is kept. | [diagnostics](references/diagnostics.md), fix, send again. |
| `provisioning_failed` | The backing entity could not be created or checked; the Relation stays and retries. | Read `error_messages` below; fix the cause; it recovers, or `DROP` and recreate. |

```sql
DESCRIBE STREAM COLUMNS "<database>"."<schema>"."<name>";
SELECT name, relation_type, state, entity_path, error_messages FROM deltastream.sys."relations" WHERE name = '<name>';
```

(`DESCRIBE CHANGELOG`, `TABLE`, `MANAGED TABLE` for those types.)

A Relation the License blocks has a `relations` row with `state` `errored` and an `error_messages` starting `LicenseLimit:`; free capacity, or escalate to your cluster administrator per the escalation rule above to install a License with a higher limit. A running Relation whose change is held keeps `created` and shows the message; nothing to do, it clears when capacity is freed or a License is installed.

Done when `state` = `created` and the described columns equal the approved list. Data flow and queries belong to `deltastream-streaming-queries`.

## 6. Drop

```sql
DROP STREAM "<database>"."<schema>"."<name>";
```

Send it with `drop_resource`. Also `DROP CHANGELOG`, `DROP TABLE`, `DROP MANAGED TABLE`, `DROP TRIGGER`, `DROP RELATION`; the name is fully qualified. The topic, stream or external table behind it stays (a Managed Table's data goes with it). Terminate a running query that uses the Relation first (`DROP TRIGGER` is blocked at admission while any non-terminating planned StreamingQuery references it).

Done when the step 2 `SELECT` on `deltastream.sys."relations"` returns no row for the name.

## 7. Export to Terraform

Call `export_resource` (`admin`-only) to render all live resources in the Organization — including Streams, Changelogs, Table Relations, Managed Tables, and Triggers alongside their Stores, Connections, and queries — as Terraform HCL with `import` blocks. Each Store-backed Relation references its exported Store by attribute, each Trigger Relation emits `depends_on` for its exported Connection (rather than attribute interpolation in `sql`), and exported queries interpolate each exported Relation's computed `qualified_name` so Terraform orders them automatically.
