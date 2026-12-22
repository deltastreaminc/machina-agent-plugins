---
name: deltastream-store
description: "Connect data systems and webhook destinations in DeltaStream Machina: create, update, drop, and troubleshoot Kafka, Kinesis, CDC, warehouse, or lakehouse Stores and outbound HTTP Connections, manage Credentials, write test records, or export Terraform."
---

# Create, update, or drop a Store

A **Store** is a connection to one external data system; a **Connection** is a reusable outbound destination (such as an HTTPS REST endpoint with optional authentication) used by Trigger Relations for webhook delivery ([connection](references/connection.md)). Every credential property in DSQL — including `'auth.bearer.token'` and `'auth.api_key.value'` on Connections — is a **Secret reference** `'<credential-name>/<key>'` to a write-only **Credential** in the same Organization; inline plaintext literals are rejected. Create Credentials in preference order: **1. `machina` CLI**, **2. `curl` + REST API**, **3. MCP (`create_credential`)**. `CREATE`/`UPDATE`/`DROP` on Stores and Connections, and Credential writes (`create`, `update`, `drop`), are `admin`-only — non-admin roles and M2M `Client` callers cannot create Credentials (`VIEW` on `Store` and `Connection` is grantable to custom roles).

**Use the `question` tool for every user input** (choices, approvals, answers, and checks after user-run steps with options **Done**, **I hit an error**, **Not yet**). Batch open questions into one call with the proposed answer first (marked recommended), and include all commands, DDL, explanations, and success criteria inside the question text itself. Without a `question` tool, send one numbered list with proposed answers marked "(recommended)".

**Cluster-admin escalation:** When a capability requires a cluster administrator (a Store setting with no SQL property, enabling Credential writes, creating a Schema Registry, cluster-side network checks, Backups, or a License change), stop and query `SELECT email, slack, url, note FROM deltastream.sys."admin_contact";` on `query_catalog`. **Done when** the hand-off message names the Store and specific setting or action needed and includes every non-empty `email`, `slack`, `url`, and `note` from `admin_contact` (or states that no admin contact is configured).

Kinds beyond KafkaStore, S3Store and KinesisStore (ClickHouse, PostgreSQL, MongoDB, Snowflake, the Iceberg stores, Databricks, Oracle, Salesforce) need a License that grants them. Without one `CREATE STORE` is refused, and an existing Store shows `status` `error` with a `status_message` starting `LicenseRequired:` or `LicenseLimit:` (`SELECT name, status, status_message FROM deltastream.sys."stores";`); for `LicenseRequired:` escalate to the cluster administrator to install or renew a License that grants the feature or raises the Organization limit, and for `LicenseLimit:` free capacity or escalate to the cluster administrator to install a License with a higher limit.

## 0. Prerequisite: MCP is available

Connect to the Host endpoint (`https://<host>/mcp?roleId=<role>`; pass `organization` on every call unless the caller holds a role in only one Organization; `list_organizations` is Host-only) or the target Organization endpoint (`https://<host>/<organization>/mcp?roleId=<role>`). Name one held role via `?roleId=<role>` or the `role` tool argument (the argument wins; a machine uses only an Organization endpoint and may omit its bound role; `LIST` and `SHOW` are interchangeable). Call `query_catalog` with `SELECT name, type, status FROM deltastream.sys."stores";`. Done when it succeeds.

- No `query_catalog` tool: stop there. Tell the user the DeltaStream MCP server is not connected to this client and ask them (or their administrator) to add a connector for the Host endpoint or the target Organization endpoint.
- A tool error: stop and report the error text.

## 1. Ask what the user wants

Ask intent in one `question` call:

| Intent | Path |
|---|---|
| Create a new Store | steps 2C, 3, 4C, 5 |
| Update an existing Store (change a setting, rotate to a new Credential) | steps 2U, 3, 4U, 5 |
| Drop a Store | `DROP STORE "<name>";` on `drop_resource`; it is `blocked` while Relations select it; drop those first |
| Create, update, inspect, or drop a Connection (outbound HTTPS REST) | [connection](references/connection.md) |
| Export Organization resources to Terraform | step 7 |

Done when intent is fixed.

## 2C. Create: choose kind, auth mode, name

Ask which system the user connects (the table's systems are the options), then read its reference:

| System | Reference | `'type'` |
|---|---|---|
| Kafka-compatible brokers | [kafka](references/kafka.md) | `KAFKA` |
| Amazon Kinesis | [kinesis](references/kinesis.md) | `KINESIS` |
| Amazon S3 / S3-compatible | [s3](references/s3.md) | `S3` |
| ClickHouse (user-managed) | [clickhouse](references/clickhouse.md) | `CLICKHOUSE` |
| PostgreSQL | [postgresql](references/postgresql.md) | `POSTGRESQL` |
| MongoDB / Atlas | [mongodb](references/mongodb.md) | `MONGODB` |
| Snowflake | [snowflake](references/snowflake.md) | `SNOWFLAKE` |
| Databricks | [databricks](references/databricks.md) | `DATABRICKS` |
| Iceberg on AWS Glue | [iceberg-glue](references/iceberg-glue.md) | `ICEBERG_GLUE` |
| Iceberg REST catalog | [iceberg-rest](references/iceberg-rest.md) | `ICEBERG_REST` |
| Iceberg on Databricks Unity | [iceberg-unity](references/iceberg-unity.md) | `ICEBERG_DATABRICKS_UNITY` |
| Oracle | [oracle](references/oracle.md) | `ORACLE` |
| Salesforce | [salesforce](references/salesforce.md) | `HTTP` with `'http.type' = 'salesforce'` |

Then ask every remaining question in **one** `question` call: the auth mode, the Store name (propose one from the system, such as `warpstream`), each property the reference marks required (`uris`, region, mechanism, ...), and whether the Credential exists. Check the role fits the job (sink-only kinds cannot be read; source-only kinds cannot be written; the reference states it) and the name is free:

```sql
SELECT name, type, status FROM deltastream.sys."stores" WHERE name = '<name>';
```

Done when kind, auth mode and a DNS-label name (1-63 lowercase letters, digits, `-`; not `managed`) are fixed and the query returns no row. A row means the name is taken: pick another, or switch to the update path.

## 2U. Update: find the Store and the change

```sql
SELECT name, type, status, uris, has_credentials FROM deltastream.sys."stores" WHERE name = '<name>';
```

Done when one row returns. Read the reference for its `type`, then ask what changes:

- **Settings** (URI, region, TLS, ...): list only the properties that change; they merge field by field. No Credential step needed.
- **Update groups**: any property of a credential group replaces the whole group, so restate it complete; the reference's "Update groups" names each group and its quirks. Properties outside a group merge field by field.
- **Credentials**: ask whether the new value goes into the **same Credential** (rotate the value in place: no statement needed, the Store re-verifies on its own; run step 3 to confirm the keys, then step 5 to confirm readiness) or into a **different Credential** (restate the whole credential group per the reference's "Update groups", then continue).
- **Auth mode switch** (for example static keys to IAM role): the new mode's properties replace the whole group.

Done when the changed properties are listed and each is one the reference names. A setting with no SQL property requires a cluster administrator: stop, name the setting, and escalate to your cluster administrator per `SKILL.md`. `type` is fixed; to remove a property, recreate the Store without it.

## 3. The Credential exists and has the right shape

Skip when the change needs no credential.

When step 2 did not settle whether the Credential for each credential group exists in the Organization, ask. If it does not exist, query `query_catalog` to check enabled features:

```sql
SELECT name, enabled FROM deltastream.sys."features";
```

Load [credentials](references/credentials.md) for the commands and credential rules, and pick the first available path in preference order:

1. **CLI (`machina`) — preferred** (`resource_api = true` and `api_credential_writes = true`): run `machina credential create ...` locally (or combined `machina store create -f <file> --credential-name <name> ...` using the schema in `deltastream-resource-api`, then skip step 4C and continue to step 5). Keeps values off the LLM transcript.
2. **`curl` + REST API** (`resource_api = true` and `api_credential_writes = true`): use when `machina` is not installed (`POST /api/v1/organizations/<organization>/credentials`, `X-Deltastream-Role: admin`). Keeps values off the LLM transcript.
3. **MCP** (`mcp_credential_writes = true`): only when the user accepts that raw secret values enter chat history / LLM context. Manage API-managed Credentials with `create_credential`, `list_credentials`, `update_credential`, and `drop_credential`, then continue to step 4C.

If neither `api_credential_writes` nor `mcp_credential_writes` is enabled, stop and escalate to your cluster administrator per `SKILL.md` to enable Credential writes. For CLI and `curl` paths, present commands with `<...>` placeholders for the user to run locally.

Done when the Credential exists with every required key from the store's reference: confirmed by `machina credential list` (path 1), `GET /api/v1/organizations/<organization>/credentials` (path 2), or `list_credentials` (path 3). The Secret references in `CREATE STORE` use `'<credential-name>/<key>'`.

## 4C. Create the Store

Call `create_resource` with `statement` set to the reference's `CREATE STORE` statement: Store name double-quoted, every credential property a `'<credential-name>/<key>'` reference, one statement per call. Show the statement, then ask with `question`: **Send it** (recommended) or **Change something**.

## 4U. Update the Store

```sql
UPDATE STORE "<name>" WITH ('<property>' = '<value>', ...);
```

Send it with `modify_resource`.

List only the changed properties plus, for a credential change, the whole credential group. Show the statement, then ask with `question`: **Send it** (recommended) or **Change something**.

Backups of an Organization's Stores and Credentials are managed by a cluster administrator; escalate per `SKILL.md` if a Backup is needed.

## 5. Read the result and confirm

The result is one row. An `outcome` of `ready` or `pending` continues here. Then run:

```sql
SELECT name, type, status, status_message FROM deltastream.sys."stores" WHERE name = '<name>';
```

`status` is `ready`, `error` or `pending`; read `status_message` first when it is not `ready`.

Done when `status` = `ready`. `LIST ENTITIES IN STORE "<name>";` on `query_catalog` then returns rows or an empty list without error. To write one test record to a Kafka topic or Kinesis stream, see `INSERT INTO ENTITY` in [kafka](references/kafka.md#writing-one-record) or [kinesis](references/kinesis.md#writing-one-record); Kafka delivery is not confirmed, a Kinesis put is awaited and a failure is reported without detail, so read the record back with `print_entity` in both cases to check it arrived.

An error result, a `status` of `error`, or a `pending` that outlasts a minute: load [troubleshooting](references/troubleshooting.md), which maps each error to its fix and carries the diagnosis steps of step 6.

## 6. A Store that does not become ready

Load [troubleshooting](references/troubleshooting.md) and follow "Diagnose a Store that is not ready".

Done when the Store is `ready`, or you have identified the configuration/credential fix or escalated a cluster-side network check to the cluster administrator.

## 7. Export to Terraform

To adopt an Organization's live Stores, Schema Registries, Connections, Function Sources, Functions, WorkloadSecrets, Relations, and Streaming Queries into Terraform without recreating them, call `export_resource` (also served over the Resource API at `/api/v1/organizations/<organization>/export`). It returns Terraform HCL paired with `import` blocks, keeps every credential as a plain `'<credential-name>/<key>'` reference, and notes any unmanaged resources in a header comment.

Done when `export_resource` returns the Terraform HCL and `import` blocks for the Organization.
