# Kinesis (`KINESIS`)

Amazon Kinesis Data Streams. Source and sink. Represents connection settings, not a stream.

## Auth modes and Credentials

Exactly one mode:

| Mode | Credential keys (one Credential) |
|---|---|
| Static keys | `accessKeyId`, `secretAccessKey` |
| Operator's IAM role (optionally assuming a role) | none |

```bash
machina credential create kinesis-credentials \
  --from-literal accessKeyId=<ACCESS_KEY_ID> --from-literal secretAccessKey=<SECRET_ACCESS_KEY>
```

For `curl` + REST API or MCP creation, see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "events-kinesis" WITH (
  'type' = KINESIS,
  'uris' = 'https://kinesis.us-east-1.amazonaws.com',
  'kinesis.account.id' = '123456789012',
  'kinesis.access_key_id' = 'kinesis-credentials/accessKeyId',
  'kinesis.secret_access_key' = 'kinesis-credentials/secretAccessKey'
);
```

| Property | Meaning |
|---|---|
| `uris` | Exactly `https://kinesis.<region>.amazonaws.com`; only the region is read. |
| `kinesis.account.id` | 12-digit AWS account ID. |
| `kinesis.access_key_id` / `kinesis.secret_access_key` | Secret references, same Credential, different keys, given together. |
| `kinesis.iam_role_arn` | Uses the operator's IAM role and assumes this role ARN. Exclusive with the access keys. |

## Writing one record

Send it with `write_entity`.

```sql
INSERT INTO ENTITY "pageviews" IN STORE "events-kinesis" KEY('user-1') VALUE('{"page":"home"}');
```

- One record per statement. `IN STORE` is required, and the stream is a single name (no dotted path).
- `KEY` is optional and becomes the partition key; omitting it derives a partition key from a hash of the record.
- `VALUE` (and `KEY`) are written verbatim, with no validation. Inside the quotes only `'` needs escaping, by doubling it (`''`); backslashes are literal.
- Key plus value may not exceed 1 MiB. The server refuses a request body over 4 MiB with HTTP 413, which JSON escaping of a record near the limit can reach.
- The operator does not check that the stream exists.
- The store proxy waits for each put to finish, so a failed put returns `INSERT INTO ENTITY failed: the Store did not accept the record` without detail; the cause (missing stream, denied IAM permission) is not visible. Read the stream back with `print_entity` to check the record arrived. Not idempotent: a retried insert can write a duplicate record.
- Needs `admin` or a role with entity write grants in the Organization. Keys and values are never copied into policy input or audit logs.

## Limits

Custom endpoint overrides (such as LocalStack) and an assume-role external ID have no SQL property: stop, name the option, and escalate to your cluster administrator per `SKILL.md`.

## Update groups

`kinesis.access_key_id`, `kinesis.secret_access_key`, `kinesis.iam_role_arn`: any one replaces the whole authentication block.
