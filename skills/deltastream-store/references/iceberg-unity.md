# Iceberg on Databricks Unity Catalog (`ICEBERG_DATABRICKS_UNITY`)

An Apache Iceberg catalog served by Databricks Unity Catalog. **Source only.**

## Auth modes and Credentials

Exactly one mode, inferred from the properties given:

| Mode | Credential keys |
|---|---|
| Personal access token | `token` |
| OAuth2 client credentials (one Credential) | `client-id`, `client-secret` (+ a scope, a literal) |

```bash
machina credential create databricks-unity-credentials --from-literal token=<TOKEN>
```

For OAuth2 (`--from-literal client-id=<CLIENT_ID> --from-literal client-secret=<CLIENT_SECRET>`), `curl` + REST API, or MCP creation, see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "unity-iceberg" WITH (
  'type' = ICEBERG_DATABRICKS_UNITY,
  'uris' = 'https://dbc-12345678-90ab.cloud.databricks.com',
  'iceberg.catalog.id' = 'uc_catalog',
  'iceberg.rest.token' = 'databricks-unity-credentials/token'
);
```

| Property | Meaning |
|---|---|
| `uris` | Exactly one `https://` workspace URL, one host, no query. |
| `iceberg.catalog.id` | Unity catalog name. |
| `iceberg.rest.s3.region` | Optional, `'AWS us-east-1'` form. |
| `iceberg.rest.token` | Secret reference: token mode. |
| `iceberg.rest.client_id` / `iceberg.rest.client_secret` | Secret references, same Credential: OAuth2 mode. |
| `iceberg.rest.scope` | Required with OAuth2. |

Token together with client credentials is an error.

## Limits

An `http://` URL has no SQL property: stop, name the option, and escalate to your cluster administrator per `SKILL.md`.

## Update groups

`iceberg.rest.token`, `iceberg.rest.client_id`, `iceberg.rest.client_secret`, `iceberg.rest.scope`: any one replaces the whole authentication group, which must then be complete.
