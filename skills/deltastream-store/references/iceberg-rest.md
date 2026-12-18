# Iceberg REST catalog (`ICEBERG_REST`)

An Apache Iceberg REST catalog (Snowflake Open Catalog, Polaris, ...). Source and sink.

## Auth modes and Credentials

Exactly one mode, inferred from the properties given:

| Mode | Credential keys |
|---|---|
| Bearer token | `token` |
| OAuth2 client credentials (one Credential) | `client-id`, `client-secret` (+ a scope, a literal) |

```bash
machina credential create iceberg-rest-credentials \
  --from-literal client-id=<CLIENT_ID> --from-literal client-secret=<CLIENT_SECRET>
```

For bearer token (`--from-literal token=<TOKEN>`), `curl` + REST API, or MCP creation, see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "iceberg-rest" WITH (
  'type' = ICEBERG_REST,
  'uris' = 'https://iceberg-catalog.example.com',
  'iceberg.catalog.id' = 'analytics',
  'iceberg.rest.s3.region' = 'AWS us-east-1',
  'iceberg.rest.client_id' = 'iceberg-rest-credentials/client-id',
  'iceberg.rest.client_secret' = 'iceberg-rest-credentials/client-secret',
  'iceberg.rest.scope' = 'PRINCIPAL_ROLE:ALL'
);
```

| Property | Meaning |
|---|---|
| `uris` | Exactly one `https://` catalog URL, one host. |
| `iceberg.catalog.id` | Catalog (warehouse) name. |
| `iceberg.rest.s3.region` | Region of the table-data bucket, `'AWS us-east-1'` form. Required. |
| `iceberg.rest.token` | Secret reference: token mode. |
| `iceberg.rest.client_id` / `iceberg.rest.client_secret` | Secret references, same Credential: OAuth2 mode. |
| `iceberg.rest.scope` | Required with OAuth2. |

Token together with client credentials is an error.

## Limits

An `http://` URL has no SQL property: stop, name the option, and escalate to your cluster administrator per `SKILL.md`.

## Update groups

`iceberg.rest.token`, `iceberg.rest.client_id`, `iceberg.rest.client_secret`, `iceberg.rest.scope`: any one replaces the whole authentication group, which must then be complete.
