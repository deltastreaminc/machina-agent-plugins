# Create and manage Store Credentials

Every Store credential property in DSQL is a **Secret reference** `'<credential-name>/<key>'`; inline literals are rejected. Credential writes (`create`, `update`, `drop`) are **`admin`-only** — non-admin roles and M2M `Client` callers cannot create, update, or drop Credentials (machine clients cannot hold `admin`). Any Organization member can list Credential metadata (key names and timestamps; values are never returned or logged).

Create Credentials in this preference order, choosing the first path enabled in the Organization (`SELECT name, enabled FROM deltastream.sys."features";`). If neither `api_credential_writes` nor `mcp_credential_writes` is enabled, stop and escalate to your cluster administrator per `SKILL.md` to enable Credential writes.

## 1. `machina` CLI (preferred)

Requires `resource_api = true` and `api_credential_writes = true`. Keeps secret values off the LLM transcript. Install the version-matched CLI directly from your server (`curl -fsSL "https://<host>/downloads/cli/install.sh" | sh`), authenticate as a `User` holding `admin` (`machina login --server https://<host>` — `--organization <org-id-or-name>` is optional; when one Organization is accessible its **Organization ID** is selected automatically, otherwise pass `--organization <org-id-or-name>` or choose interactively; unique Organization names resolve to their canonical **Organization ID**; on SSH, VM, or headless hosts, invoke the `deltastream-resource-api` skill for headless login options), then create the Credential (or create the Credential and Store together):

```bash
# Literal key-value pairs
machina credential create <credential-name> \
  --from-literal <key1>=<VALUE1> \
  --from-literal <key2>=<VALUE2>

# PEM private key (Snowflake, Salesforce)
machina credential create <credential-name> \
  --from-literal username=<USER> \
  --from-file private_key=./rsa_key.p8

# Optional TLS CA or mutual TLS (Kafka, PostgreSQL, ClickHouse, MongoDB, Oracle)
machina credential create <ca-credential> --from-file ca.crt=./ca.pem
machina credential create <mtls-credential> \
  --from-file tls.crt=./client.crt --from-file tls.key=./client.key

# Combined Credential + Store creation (see deltastream-resource-api for store.yaml schema)
machina store create -f store.yaml --credential-name <credential-name> \
  --from-literal <key1>=<VALUE1> --from-literal <key2>=<VALUE2>
```

Manage existing API-managed Credentials:

```bash
machina credential list
machina credential update <credential-name> --from-literal <key1>=<NEW_VALUE1> ...
machina credential drop <credential-name>
```

## 2. `curl` and REST API

Requires `resource_api = true` and `api_credential_writes = true`. Use when `machina` is not installed; keeps secret values off the LLM transcript. Store the `Authorization` header in a `0600` curl config file (`-K auth.curl`) and read the JSON body from a `0600` file (`--data-binary @payload.json`) so neither tokens nor secret values appear in process arguments or shell history. For the full REST API reference, invoke the `deltastream-resource-api` skill.

```bash
# auth.curl (chmod 600):
#   header = "Authorization: Bearer <TOKEN>"
# payload.json (chmod 600):
#   {"name":"<credential-name>","data":{"<key1>":"<VALUE1>","<key2>":"<VALUE2>"}}

# Create (returns 201 Created; metadata only)
curl --fail-with-body -sS -K auth.curl -X POST \
  "https://<host>/api/v1/organizations/<organization>/credentials" \
  -H "X-Deltastream-Role: admin" \
  -H "Content-Type: application/json" \
  --data-binary @payload.json

# Build payload.json from a PEM file (keys or TLS certificates) without putting secrets on argv
(umask 077 && jq -n --rawfile key ./rsa_key.p8 \
  '{name:"<credential-name>",data:{username:"<USER>",private_key:$key}}' > payload.json)
```

Other operations:
- **List:** `GET /api/v1/organizations/<organization>/credentials`
- **Replace all keys:** `PUT /api/v1/organizations/<organization>/credentials/<name>` with `{"data":{...}}`
- **Delete:** `DELETE /api/v1/organizations/<organization>/credentials/<name>`

## 3. MCP tools

Requires `mcp_credential_writes = true`. Only use when the user accepts that raw secret values passed in chat enter the conversation history and LLM context.

- `create_credential` (`admin`-only): `name` (DNS-1123 label, max 53 chars) and `data` (non-empty map of valid Credential keys to UTF-8 strings, max 512 KiB total). Refuses to overwrite an existing Credential.
- `list_credentials`: lists API-managed Credentials (name, key names, timestamps; never values).
- `update_credential` (`admin`-only): full replacement of `data` on an API-managed Credential; refuses removing keys still referenced by a Store, SchemaRegistry, or WorkloadSecret.
- `drop_credential` (`admin`-only): deletes an API-managed Credential; refuses any Credential still referenced by a Store, SchemaRegistry, or WorkloadSecret.

## Rules every Credential follows

- Same Organization as the Store.
- A credential group (username + password, access key + secret key, client ID + secret, certificate + key) lives in **one Credential** under **different keys**. Databricks is the exception: the app token and S3 keys may be in separate Credentials.
- PEM material is the whole file, `-----BEGIN ...` line included.
- Pass values verbatim using `--from-literal`, `--from-file`, or `jq --rawfile` so no stray newline or whitespace is added.
- In `CREATE STORE` / `UPDATE STORE`, reference each key as `'<credential-name>/<key>'` (for example `'kafka-credentials/username'`).
