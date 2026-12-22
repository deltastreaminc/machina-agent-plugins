# Oracle (`ORACLE`)

An Oracle database used as a change-data-capture source. **Source only.**

## Auth and Credentials

Password only:

| Mode | Credential keys (one Credential) |
|---|---|
| Password | `username`, `password` |
| Optional TLS CA | `ca.crt` |
| Optional mutual TLS | `tls.crt`, `tls.key` |

```bash
machina credential create oracle-credentials \
  --from-literal username=<USERNAME> --from-literal password=<PASSWORD>
```

For `curl` + REST API or MCP creation (plus TLS CA / mTLS `--from-file`), see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "erp-oracle" WITH (
  'type' = ORACLE,
  'uris' = 'oracle://oracle.example.com:1521',
  'oracle.service_name' = 'ORCLPDB1',
  'oracle.username' = 'oracle-credentials/username',
  'oracle.password' = 'oracle-credentials/password'
);
```

| Property | Meaning |
|---|---|
| `uris` | Exactly one `oracle://host:port`; port required, no path, query or host list. |
| `oracle.service_name` | Oracle service name. |
| `oracle.username` / `oracle.password` | Secret references, same Credential, given together. |
| `tls.disabled`, `tls.verify_server_hostname`, `tls.protocols`, `tls.cipher_suites` | TLS is on by default. |
| `tls.ca_cert_file` | Secret reference to the CA. |
| `tls.client.cert_file` / `tls.client.key_file` | Secret references, given together. |

## Limits

An encrypted client key passphrase has no SQL property: stop, name the option, and escalate to your cluster administrator per `SKILL.md`. Entity creation (`CREATE ENTITY`) is unsupported for Oracle.

## Update groups

`oracle.username` + `oracle.password` go together. `tls.client.cert_file` + `tls.client.key_file` go together.
