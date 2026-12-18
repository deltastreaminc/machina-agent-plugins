# ClickHouse (`CLICKHOUSE`)

A user-managed ClickHouse server. **Sink only.** Not the hidden Managed Store (that one is managed for you and needs no Credential).

## Auth modes and Credentials

| Mode | Credential keys (one Credential) |
|---|---|
| Password | `username`, `password` |
| Optional TLS CA | `ca.crt` |
| Optional mutual TLS | `tls.crt`, `tls.key`, optional `ca.crt` |
| Certificate (no password) | Requires a cluster administrator (no SQL property) |

```bash
machina credential create clickhouse-credentials \
  --from-literal username=<USERNAME> --from-literal password=<PASSWORD>
```

For `curl` + REST API or MCP creation (plus TLS CA / mTLS `--from-file`), see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "analytics-clickhouse" WITH (
  'type' = CLICKHOUSE,
  'uris' = 'clickhouse://ch.example.com:8443',
  'clickhouse.username' = 'clickhouse-credentials/username',
  'clickhouse.password' = 'clickhouse-credentials/password'
);
```

| Property | Meaning |
|---|---|
| `uris` | Exactly one `clickhouse://host:port`; port required, no path, no host list. |
| `clickhouse.username` / `clickhouse.password` | Secret references to the **same** Credential, different keys. They are one group. |
| `tls.disabled`, `tls.verify_server_hostname`, `tls.protocols`, `tls.cipher_suites` | TLS is on by default. |
| `tls.ca_cert_file` | Secret reference to the CA. |
| `tls.client.cert_file` / `tls.client.key_file` | Secret references, given together. |

## Limits

Certificate authentication (no password) and password authentication with `'tls.disabled' = TRUE` have no SQL property: stop, name the option, and escalate to your cluster administrator per `SKILL.md`.

## Update groups

`clickhouse.username` + `clickhouse.password`: either replaces both. `tls.client.cert_file` + `tls.client.key_file` go together.
