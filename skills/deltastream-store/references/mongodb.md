# MongoDB (`MONGODB`)

MongoDB or Atlas. Source and sink.

## Auth modes and Credentials

| Mode | Credential keys (one Credential) |
|---|---|
| SCRAM | `username`, `password` |
| X.509 | Requires a cluster administrator (no SQL property) |
| AWS | Requires a cluster administrator (no SQL property) |
| Optional TLS CA | `ca.crt` |

If the user needs X.509 or AWS authentication, stop, name the option, and escalate to your cluster administrator per `SKILL.md`.

```bash
machina credential create mongodb-credentials \
  --from-literal username=<USERNAME> --from-literal password=<PASSWORD>
```

For `curl` + REST API or MCP creation (plus TLS CA `--from-file`), see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "catalog-mongo" WITH (
  'type' = MONGODB,
  'uris' = 'mongodb://a.example.com:27017,mongodb://b.example.com:27017',
  'mongodb.username' = 'mongodb-credentials/username',
  'mongodb.password' = 'mongodb-credentials/password',
  'mongodb.scram.mechanism' = SHA256
);
```

| Property | Meaning |
|---|---|
| `uris` | Comma-separated: 1-64 `mongodb://host:port` of one scheme, or exactly one `mongodb+srv://host` (no port). No credentials, path or options. |
| `mongodb.username` / `mongodb.password` | Secret references, same Credential, given together; sets SCRAM. |
| `mongodb.scram.mechanism` | `SHA1` or `SHA256`; omit to let the server negotiate. |
| `tls.disabled`, `tls.verify_server_hostname`, `tls.protocols`, `tls.cipher_suites` | TLS is on by default. |
| `tls.ca_cert_file` | Secret reference to the CA. |

## Limits

X.509 authentication, AWS authentication, and client certificates have no SQL property: stop, name the option, and escalate to your cluster administrator per `SKILL.md`.

## Update groups

`mongodb.username`, `mongodb.password`, `mongodb.scram.mechanism`: any one replaces the whole authentication block, so restate the credentials.
