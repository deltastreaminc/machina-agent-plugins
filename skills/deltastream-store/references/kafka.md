# Kafka (`KAFKA`)

Kafka-compatible brokers (Apache Kafka, Confluent Cloud, WarpStream). Source and sink. Needs `uris`; auth is none or SASL.

## Auth modes and Credentials

| Mode | Credential keys (one Credential) |
|---|---|
| No auth, no TLS Credential | none |
| SASL `PLAIN` / `SCRAM-SHA-256` / `SCRAM-SHA-512` | `username`, `password` |
| Optional TLS CA | `ca.crt` (PEM) |
| Optional mutual TLS | `tls.crt`, `tls.key` (one Credential) |

Confluent Cloud: `uris` is the cluster bootstrap server; username and password are the cluster API key and secret, mechanism `PLAIN`.

WarpStream: `uris` is the WarpStream cluster bootstrap address from the WarpStream console; create a credential in the WarpStream console and set `'kafka.sasl.hash_function'` to match your cluster's SASL configuration (commonly `SHA512` or `PLAIN`).

```bash
machina credential create kafka-credentials \
  --from-literal username=<USERNAME> --from-literal password=<PASSWORD>
```

For `curl` + REST API or MCP creation (plus TLS CA / mTLS `--from-file`), see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "orders-kafka" WITH (
  'type' = KAFKA,
  'uris' = 'broker-1.example.com:9092,broker-2.example.com:9092',
  'kafka.sasl.hash_function' = SHA512,
  'kafka.sasl.username' = 'kafka-credentials/username',
  'kafka.sasl.password' = 'kafka-credentials/password'
);
```

| Property | Meaning |
|---|---|
| `uris` | Comma-separated `host:port`, no scheme, no `@`, no duplicates. |
| `kafka.sasl.hash_function` | `NONE`, `PLAIN`, `SHA256`, `SHA512`. Required with the two credentials. |
| `kafka.sasl.username` / `.password` | Secret references, same Credential, different keys. |
| `tls.disabled`, `tls.verify_server_hostname` | `TRUE`/`FALSE`. TLS is on by default. |
| `tls.protocols`, `tls.cipher_suites` | Comma-separated. |
| `tls.ca_cert_file` | Secret reference to the CA. |
| `tls.client.cert_file` / `tls.client.key_file` | Secret references, given together. |
| `topic_create_prefix` | `^[a-zA-Z0-9._-]*$`, max 255. |
| `schema_registry.name` | Names an existing `SchemaRegistry` in the Organization (Avro keys/values). |

## Writing one record

Send it with `write_entity`.

```sql
INSERT INTO ENTITY "orders" IN STORE "orders-kafka" KEY('customer-42') VALUE('{"name":"O''Brien"}');
```

- One record per statement, no headers. `IN STORE` is required, and the topic is a single name (no dotted path).
- `KEY` is optional; leaving it out writes a null key.
- **The key is stored wrapped.** The store proxy writes the protobuf encoding of a `BytesValue`, not the bare key: the key bytes on the broker are `0x0a`, a length varint, then your key (for `customer-42`: `0a 0b` followed by the 11 characters). A keyless record has a null key and no wrapper. To read a key back, decode the bytes as a protobuf `google.protobuf.BytesValue` and take its `value`; for keys under 128 bytes that is the key after the first two bytes. Consumers that expect the plain key (for example a plain string deserializer) will see the two extra leading bytes. Values are not wrapped.
- `VALUE` (and `KEY`) are written verbatim: no format option, no schema-registry encoding, no schema check, so JSON text can land in an Avro topic. Inside the quotes only `'` needs escaping, by doubling it (`''`). Backslashes are literal (`\n` is the two characters `\` and `n`); double quotes and braces need no escaping.
- Keep key plus value under 1,000,000 bytes. The operator accepts up to 1 MiB, but the broker client refuses a request over about 1,000,000 bytes and only logs it (see delivery below). The server refuses a request body over 4 MiB with HTTP 413, which JSON escaping of a record near the limit can reach.
- The operator does not check that the topic exists.
- An internal Store failure returns `INSERT INTO ENTITY failed: the Store did not accept the record` without detail.
- Not idempotent: a retried insert can write a duplicate record.
- **Delivery is not confirmed.** A success result (`outcome` `accepted`) means the request was accepted, not that the broker acknowledged it. A missing topic, a denied ACL or a broker timeout is only logged by the store proxy and the record can be lost silently. Read the topic back with `print_entity` to confirm.
- Needs `admin` or a role with entity write grants in the Organization. Record keys and values are never copied into policy input or audit logs.
- Other Store kinds reject the statement.

## Limits

- SASL with `'tls.disabled' = TRUE` has no SQL property: stop, name the option, and escalate to your cluster administrator per `SKILL.md`.
- MSK IAM and `CONFLUENT_KAFKA` are not accepted.
- A `SchemaRegistry` cannot be created through MCP. If Avro is needed and none exists (`LIST SCHEMA_REGISTRIES;`), escalate to your cluster administrator per `SKILL.md` to create it; the Store can be created first, and its workloads report `SchemaRegistryUnavailable` until the registry is ready.

## Update groups

`kafka.sasl.hash_function`, `kafka.sasl.username`, `kafka.sasl.password` (a lone password is an error); `tls.client.cert_file` + `tls.client.key_file` go together.
