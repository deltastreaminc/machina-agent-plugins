# Iceberg on AWS Glue (`ICEBERG_GLUE`)

An Apache Iceberg catalog in AWS Glue with data in S3. Source and sink.

## Auth modes and Credentials

Exactly one mode:

| Mode | Credential keys (one Credential) |
|---|---|
| Static access keys | `access-key-id`, `secret-access-key` |
| Operator's IAM role, optionally assuming `iam_role_arn` with `iam_external_id` | none |

```bash
machina credential create aws-credentials \
  --from-literal access-key-id=<ACCESS_KEY_ID> --from-literal secret-access-key=<SECRET_ACCESS_KEY>
```

For `curl` + REST API or MCP creation, see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "iceberg-glue" WITH (
  'type' = ICEBERG_GLUE,
  'uris' = 's3://example-warehouse/iceberg',
  'iceberg.catalog.id' = '123456789012',
  'aws.region' = 'AWS us-east-1',
  'aws.access_key_id' = 'aws-credentials/access-key-id',
  'aws.secret_access_key' = 'aws-credentials/secret-access-key'
);
```

| Property | Meaning |
|---|---|
| `uris` | Exactly one `s3://<bucket>[/<prefix>]`, the default table location. |
| `iceberg.catalog.id` | 12-digit AWS account ID owning the Glue catalog. |
| `aws.region` | `'AWS us-east-1'` form. |
| `aws.access_key_id` / `aws.secret_access_key` | Secret references, same Credential, given together. |
| `aws.iam_role_arn` / `aws.iam_external_id` | IAM role mode; the external ID needs the role. Exclusive with the keys. |

## Limits

None: every field has a property.

## Update groups

`aws.access_key_id`, `aws.secret_access_key`, `aws.iam_role_arn`, `aws.iam_external_id`: any one replaces the whole authentication block.
