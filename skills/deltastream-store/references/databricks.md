# Databricks (`DATABRICKS`)

A Databricks workspace: statements run on a SQL warehouse, writes stage through S3. **Sink only.** Needs two credentials: a personal access token and S3 access.

## Credentials

| Credential | Keys |
|---|---|
| App token (required) | `appToken` |
| S3 static keys, one Credential (may differ from the token Credential) | `accessKeyId`, `secretAccessKey` |
| S3 via operator's IAM role | none |

S3 modes are exclusive (keys or IAM role).

```bash
machina credential create databricks-credentials --from-literal appToken=<TOKEN>
machina credential create databricks-s3-credentials \
  --from-literal accessKeyId=<ACCESS_KEY_ID> --from-literal secretAccessKey=<SECRET_ACCESS_KEY>
```

For `curl` + REST API or MCP creation, see [credentials](credentials.md).

## Statement

```sql
CREATE STORE "lakehouse-databricks" WITH (
  'type' = DATABRICKS,
  'uris' = 'https://dbc-00000000-0000.cloud.databricks.com',
  'databricks.app_token' = 'databricks-credentials/appToken',
  'databricks.warehouse_id' = '0123456789abcdef',
  'databricks.cloud.region' = 'AWS us-east-1',
  'databricks.cloud.s3.bucket' = 'my-bucket/staging',
  'aws.access_key_id' = 'databricks-s3-credentials/accessKeyId',
  'aws.secret_access_key' = 'databricks-s3-credentials/secretAccessKey'
);
```

| Property | Meaning |
|---|---|
| `uris` | Exactly one workspace `https://` URL, one host. |
| `databricks.app_token` | Secret reference to the token. |
| `databricks.warehouse_id`, `databricks.warehouse_port` | SQL warehouse ID (required) and port (default 443). |
| `databricks.cloud.region` | `'AWS us-east-1'` form. |
| `databricks.cloud.s3.bucket` | `bucket` or `bucket/nested/path`. |
| `aws.access_key_id` / `aws.secret_access_key` | Secret references, same Credential, given together. |
| `aws.iam_role_arn` / `aws.iam_external_id` | IAM role mode; the external ID needs the ARN. Giving both keys and a role is an error. |

## Limits

Setting a `clusterId` has no SQL property: stop, name the option, and escalate to your cluster administrator per `SKILL.md`.

## Update groups

`aws.*` credential properties replace the whole S3 group (a lone secret key is rejected). `databricks.app_token` replaces only the token.
