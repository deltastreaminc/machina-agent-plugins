# PostgreSQL (`POSTGRESQL`)

A PostgreSQL database (the database is the URI path). Source and sink.

## Auth modes and Credentials

| Mode | Credential keys (one Credential) |
|---|---|
| Password | `username`, `password` |
| Certificate (client cert, no credentials) | `tls.crt`, `tls.key` |
| Optional TLS CA | `ca.crt` |

```bash
machina credential create postgresql-credentials \
  --from-literal username=<USERNAME> --from-literal password=<PASSWORD>
```

For `curl` + REST API or MCP creation (plus TLS CA / mTLS `--from-file`), see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "orders-postgres" WITH (
  'type' = POSTGRESQL,
  'uris' = 'postgresql://postgres.example.com:5432/orders',
  'postgres.username' = 'postgresql-credentials/username',
  'postgres.password' = 'postgresql-credentials/password'
);
```

| Property | Meaning |
|---|---|
| `uris` | Exactly one `postgres://` or `postgresql://host:port[/database]`; port required, one host (no host list). |
| `postgres.username` / `postgres.password` | Secret references, same Credential, given together; sets Password auth. |
| `tls.disabled`, `tls.verify_server_hostname`, `tls.protocols`, `tls.cipher_suites` | TLS is on by default. |
| `tls.ca_cert_file` | Secret reference to the CA. |
| `tls.client.cert_file` / `tls.client.key_file` | Secret references, given together. With no credentials this sets Certificate auth. |

## Limits

An encrypted client key passphrase has no SQL property: stop, name the option, and escalate to your cluster administrator per `SKILL.md`.

## Update groups

`postgres.username` + `postgres.password` go together. `tls.client.cert_file` + `tls.client.key_file` go together.
