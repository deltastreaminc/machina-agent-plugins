# Connection (`REST`)

A **Connection** is a reusable outbound destination resource (such as an HTTPS REST endpoint with optional authentication) used for webhook delivery through Trigger Relations. It is not a Store or a SchemaRegistry, and it is available on all tiers (not gated by License).

> **Secret references only — never inline plaintext tokens or API keys.**
> `'auth.bearer.token'` and `'auth.api_key.value'` **MUST** be `<credential-name>/<key>` **Secret references** naming a write-only **Credential** in the same Organization (for example `'webhook-creds/token'`). Inline plaintext literals are rejected.

## Supported properties

| Property | Required | Notes |
|---|---|---|
| `'type'` | Yes (`CREATE`) | `REST` (identifier; not a single-quoted string). Immutable after creation. |
| `'url'` | Yes (`CREATE`) | Must use `https://` with a hostname, optional port `1`–`65535`, and no IPv6 literal, userinfo, query string, or fragment. Cluster-local and private corporate HTTPS endpoints (such as `https://agent.default.svc.cluster.local:8443`) are allowed. |
| `'auth.bearer.token'` | For Bearer auth | `<secret>/<key>` Secret reference. Sends `Authorization: Bearer <token>`. Cannot combine with API key properties or `'auth' = NONE`. |
| `'auth.api_key.name'` | For API key auth | HTTP header name (RFC 9110 token, no `.`, must contain `authorization`, `api-key`, or `apikey` case-insensitively, such as `X-Api-Key`). |
| `'auth.api_key.value'` | For API key auth | `<secret>/<key>` Secret reference. Sends `<header>: <value>`. Must be paired with `'auth.api_key.name'` on create or when switching to API key auth. |
| `'auth'` | `UPDATE` only | Set `'auth' = NONE` to clear authentication. Cannot combine with bearer or API key properties. |

## Create a Credential

Create the write-only **Credential** in the same Organization before referencing it in `CREATE CONNECTION` or `UPDATE CONNECTION` (in preference order: `machina` CLI, `curl` + REST API, or MCP `create_credential`; see [credentials](credentials.md)):

```bash
machina credential create webhook-creds --from-literal token=<TOKEN>
```

## SQL statements (MCP)

### Create (`create_resource`, `admin`-only)

```sql
-- No authentication
CREATE CONNECTION "webhook-ep"
WITH ('type' = REST, 'url' = 'https://hooks.example.com/v1');

-- Bearer token authentication (<secret>/<key> Secret reference)
CREATE CONNECTION "webhook-ep"
WITH (
  'type' = REST,
  'url' = 'https://hooks.example.com/v1',
  'auth.bearer.token' = 'webhook-creds/token'
);

-- API key authentication (<secret>/<key> Secret reference)
CREATE CONNECTION "webhook-ep"
WITH (
  'type' = REST,
  'url' = 'https://hooks.example.com/v1',
  'auth.api_key.name' = 'X-Api-Key',
  'auth.api_key.value' = 'webhook-creds/api_key'
);
```

### Update (`modify_resource`, `admin`-only)

```sql
-- Update endpoint URL only
UPDATE CONNECTION "webhook-ep"
WITH ('url' = 'https://hooks.example.com/v2');

-- Rotate Bearer token to a new Secret key
UPDATE CONNECTION "webhook-ep"
WITH ('auth.bearer.token' = 'webhook-creds-v2/token');

-- Switch to API key authentication (both name and value required when switching)
UPDATE CONNECTION "webhook-ep"
WITH (
  'auth.api_key.name' = 'X-Api-Key',
  'auth.api_key.value' = 'webhook-creds/api_key'
);

-- Rotate API key value while keeping the existing header name
UPDATE CONNECTION "webhook-ep"
WITH ('auth.api_key.value' = 'webhook-creds-v2/api_key');

-- Clear authentication
UPDATE CONNECTION "webhook-ep"
WITH ('auth' = NONE);
```

### Inspect (`query_catalog`)

```sql
LIST CONNECTIONS;
SHOW CONNECTIONS;
DESCRIBE CONNECTION "webhook-ep";

SELECT name, type, url, auth_method, auth_header_name, has_credentials, status, status_message
FROM deltastream.sys."connections"
WHERE name = 'webhook-ep';
```

`deltastream.sys."connections"` columns: `namespace`, `name`, `type`, `url`, `auth_method` (`NONE`, `BEARER`, `API_KEY`), `auth_header_name`, `has_credentials`, `status` (`ready`, `pending`, `error`), `status_message`, `marked_for_deletion`, `created_at`. It never exposes Secret names, keys, or values.

### Drop (`drop_resource`, `admin`-only)

```sql
DROP CONNECTION "webhook-ep";
```

**Referential deletion guard:** `DROP CONNECTION` is blocked while any Trigger Relation in the same Organization references the Connection. Drop all referencing Triggers first.

## Readiness and automatic restart

- **No active HTTP probing:** Connection validation checks URL syntax and resolves referenced Credentials (`status` = `ready`) without sending `GET`/`HEAD` requests to `url`, because webhook endpoints are event-driven and may reject probes or have side effects.
- **Automatic dependency restart:** Updating a Connection's `url` or authentication configuration, or rotating the value inside its backing Credential, automatically restarts every running `StreamingQuery` that uses that Connection through a savepoint with the refreshed credentials. No manual query restart is needed.

## RBAC

- `CREATE CONNECTION`, `UPDATE CONNECTION`, and `DROP CONNECTION` are `admin`-only.
- `VIEW` on `Connection` is grantable to custom roles (`GRANT VIEW ON CONNECTION "webhook-ep" TO ROLE "<role>";`), allowing non-admin developers to inspect the Connection and declare Triggers against it.

## `machina` CLI

When the Resource API is enabled, you can also manage Connections from the terminal (secret values are never passed on the command line — only `<secret>/<key>` Secret references):

```bash
machina connection create webhook-ep \
  --url https://hooks.example.com/v1 \
  --auth-type BearerToken \
  --bearer-token-ref webhook-creds/token

machina connection list

machina connection update webhook-ep --url https://hooks.example.com/v2
machina connection update webhook-ep --clear-auth

machina connection drop webhook-ep
```

To declare a Trigger Relation over a Ready Connection, invoke the `deltastream-relations` skill.
