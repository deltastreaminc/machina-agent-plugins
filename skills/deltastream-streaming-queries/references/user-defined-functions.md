# Function Sources and Functions

Use this when a query needs a Java function the built-ins lack. A **Function Source** points at a JAR in object storage; a **Function** is one Java scalar function in that JAR. A query calls a Ready Function like a built-in ([functions](functions.md)). A function that reads secrets uses WorkloadSecrets ([workload-secrets](workload-secrets.md)).

## Roles

| Statement | Tool | Role |
|---|---|---|
| `CREATE FUNCTION_SOURCE`, `DROP FUNCTION_SOURCE` | `create_resource`, `drop_resource` | `admin` or a role with `CREATE` / `MODIFY` (or ownership for `DROP`) on `FunctionSource` |
| `CREATE SECRET`, `DROP SECRET` | `create_resource`, `drop_resource` | `admin` |
| `LIST FUNCTION_SOURCES`, `DESCRIBE FUNCTION_SOURCE` | `query_catalog` | `admin` or a role with matching `VIEW` grants (or ownership for `DESCRIBE`) on `FunctionSource` |
| `CREATE FUNCTION` | `create_resource` | `admin` or a role with `CREATE` on `Function` and `VIEW` (or ownership) on the referenced `FunctionSource` |
| `DROP FUNCTION` | `drop_resource` | `admin`, the Function's Owner role, or a role with `MODIFY` on `Function` |
| `LIST`, `DESCRIBE` of Functions and Secrets | `query_catalog` | `admin` or a role with matching `VIEW` grants (the `deltastream-relations` skill owns the statement forms) |

A permission error on a statement: report it and the statement to the user so an Organization `admin` can grant the needed privilege (or follow **Escalation** in `SKILL.md`).

## 1. The JAR is in object storage

The user builds the JAR. Give them the upload command with their values in the placeholders and offer to run it:

```bash
aws s3 cp <file>.jar s3://<bucket>/<path>/<file>.jar
gcloud storage cp <file>.jar gs://<bucket>/<path>/<file>.jar
```

Done when the user confirms the upload and gives the `s3://` or `gcs://` URI.

## 2. Create the Function Source

```sql
CREATE FUNCTION_SOURCE "<source>" WITH ('uri'='s3://<bucket>/<path>/<file>.jar', 'description'='<text>');
```

`'uri'` is required and takes `s3://` or `gcs://`; `'description'` is optional.

Done when `DESCRIBE FUNCTION_SOURCE "<source>";` shows `status` = `ready`. Otherwise read `status_message` first; if bucket access fails, follow **Escalation** in `SKILL.md` so the cluster administrator can verify the Organization's storage access.

Drift: a source in `ArtifactDrifted` means the object at the URI changed; follow **Escalation** in `SKILL.md`. Drift clears when the object returns to the accepted checksum, and until then the source's Functions are not Ready.

## 3. Create the Function

```sql
CREATE FUNCTION Upper1(s VARCHAR) RETURNS VARCHAR LANGUAGE JAVA
  WITH ('source.name'='<source>', 'class.name'='com.example.Upper');
```

One scalar function per statement, `LANGUAGE JAVA`, with `'source.name'` and `'class.name'`. A Function name has one definition and no overloads; to change it, `DROP FUNCTION` then `CREATE FUNCTION`.

Done when `DESCRIBE FUNCTION Upper1;` shows `status` = `ready`.

## Drop

```sql
DROP FUNCTION Upper1(VARCHAR);
DROP FUNCTION_SOURCE "<source>";
```

Both go to `drop_resource`. Drop a Function after the queries whose plan uses it are terminated, and a Function Source after the Functions that name it. Done when `LIST FUNCTIONS;` and `LIST FUNCTION_SOURCES;` no longer show the names.
