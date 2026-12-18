# Snowflake (`SNOWFLAKE`)

Snowflake with key-pair authentication. **Sink only.**

## Credential

One Credential, three distinct keys; `passphrase` only for an encrypted key:

| Key | Content | Type |
|---|---|---|
| `username` | Snowflake user | `text` |
| `private_key` | PEM private key (`rsa_key.p8`) | `key` |
| `passphrase` | Key passphrase (optional) | `text` |

Provider-side first: `openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out rsa_key.p8 -nocrypt` (omit `-nocrypt` for an encrypted key), `openssl rsa -in rsa_key.p8 -pubout -out rsa_key.pub`, then `ALTER USER <user> SET RSA_PUBLIC_KEY='<key body without BEGIN/END lines>';`.

```bash
machina credential create snowflake-credentials \
  --from-literal username=<USER> --from-file private_key=rsa_key.p8
```

For `curl` + REST API or MCP creation (add `--from-literal passphrase=<PASSPHRASE>` for an encrypted key), see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "warehouse-snowflake" WITH (
  'type' = SNOWFLAKE,
  'uris' = 'https://myorg-myaccount.snowflakecomputing.com',
  'snowflake.account_id' = 'myorg-myaccount',
  'snowflake.role_name' = 'DELTASTREAM_ROLE',
  'snowflake.warehouse_name' = 'DELTASTREAM_WH',
  'snowflake.cloud.region' = 'AWS us-west-2',
  'snowflake.username' = 'snowflake-credentials/username',
  'snowflake.client.key_file' = 'snowflake-credentials/private_key'
);
```

| Property | Meaning |
|---|---|
| `uris` | Exactly one `https://host[:port]`, one host. |
| `snowflake.account_id`, `snowflake.role_name`, `snowflake.warehouse_name` | All required. |
| `snowflake.cloud.region` | `<provider> <region>`, e.g. `'AWS us-west-2'`. Required. |
| `snowflake.username` / `snowflake.client.key_file` | Secret references, same Credential, given together. |
| `snowflake.client.key_passphrase` | Secret reference, same Credential, optional. |

## Limits

None: every field has a property.

## Update groups

`snowflake.username`, `snowflake.client.key_file`, `snowflake.client.key_passphrase`: any one replaces the whole credentials block; omitting the passphrase removes it.
