# Salesforce (`HTTP` with `'http.type' = 'salesforce'`)

A Salesforce org read by REST polling, authenticated with the OAuth2 JWT bearer flow. **Source only.** Salesforce is the v2 `HTTP` Store type: both `'type' = HTTP` and `'http.type' = 'salesforce'` are required on create.

## Credential

One Credential, three distinct keys, all required:

| Key | Content | Type |
|---|---|---|
| `client-id` | Connected-app consumer key | `text` |
| `private-key` | PEM RSA key that signs the JWT | `key` |
| `username` | User the JWT is issued for | `text` |

```bash
machina credential create salesforce-credentials \
  --from-literal client-id=<CONSUMER_KEY> --from-literal username=<USERNAME> \
  --from-file private-key=server.key
```

For `curl` + REST API or MCP creation, see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "crm-salesforce" WITH (
  'type' = HTTP,
  'http.type' = 'salesforce',
  'uris' = 'https://login.salesforce.com',
  'http.api_version' = 'v62.0',
  'http.client_id' = 'salesforce-credentials/client-id',
  'http.private_key' = 'salesforce-credentials/private-key',
  'http.username' = 'salesforce-credentials/username'
);
```

| Property | Meaning |
|---|---|
| `http.type` | Must be `salesforce`. Selects the kind; not stored. |
| `uris` | Exactly one absolute `https` login URL (`login.salesforce.com`, a sandbox, or My Domain). |
| `http.api_version` | `v<major>.<minor>`; default `v62.0`. |
| `http.client_id` / `http.private_key` / `http.username` | Secret references, same Credential, all three required. |

## Limits

`http.api_key` and any non-JWT authentication are not accepted.

## Update groups

`http.client_id`, `http.private_key`, `http.username`: any one replaces the whole group, so all three are restated (a lone one is rejected). `http.type` may be repeated with the same value.
