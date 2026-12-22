# Store troubleshooting

## Error results

| Result | Cause | Fix |
|---|---|---|
| Error: credential properties must be a Secret reference | A literal credential was given | Use `'<credential-name>/<key>'`. |
| Error: property not valid for this kind, or not accepted | Wrong property name, or a property the operator does not accept | Use only properties from the kind's reference. |
| Setting has no SQL property | The option (insecure plaintext, endpoint overrides, MongoDB X.509/AWS auth, ClickHouse certificate auth, encrypted client key passphrases, Databricks `clusterId`, or non-JWT Salesforce) requires cluster-administrator configuration | Stop, name the setting, and escalate to your cluster administrator per `SKILL.md`. |
| `this statement runs on the <tool> tool` | The statement went to the wrong tool | Resend it on the named tool. |
| Error: name already used / `managed` reserved | Name collision | Pick another name. |
| Error: lone property of a group, or `changed concurrently` | Partial credential group, or a concurrent edit | Restate the whole group; rerun. |
| Error: not authorized | The caller does not hold `admin` (non-admin roles with `VIEW` can list and describe Stores only) | Stop. Ask your Organization administrator to grant the required role or add you to the `admin` role. |
| `pending`, `SecretNotReady` | Credential, key, or value missing or misnamed | Rerun step 3; the Store recovers within 15 s of the fix. |
| `error`, `InvalidConfiguration` | The Store configuration or its Credential contents cannot form a connection (for example an authentication type without its block, an unparsable endpoint or one that names several hosts, or a certificate and key that do not match); the message names the field and never a value | Edit the Store or replace the Credential contents named in the message. It recovers on the next reconcile; no wait. |
| `error` or `pending`, "Store connection verification failed." | DeltaStream could not connect or log in; the status message withholds the underlying cause | Follow "Diagnose a Store that is not ready" below. |

## Diagnose a Store that is not ready

DeltaStream verifies connections from its own service and keeps the low-level cause out of the status message. Narrow down the failing layer in this order and show the user each result:

1. **Status.** Read it through MCP:

   ```sql
   SELECT name, type, status, status_message, uris FROM deltastream.sys."stores" WHERE name = '<name>';
   ```

   `SecretNotReady`: back to step 3. `InvalidConfiguration`: fix the field the message names. "Store connection verification failed.": continue.
2. **Check targets.** Derive the `host:port` target list from `uris` and verify each hostname and port with the user:
   - Kafka and other comma-separated lists: every entry (all brokers).
   - `host:port` after `clickhouse://`, `oracle://`, `postgresql://`, `mongodb://`: as written.
   - `https://host[:port]` (Databricks, Iceberg REST and Unity, Snowflake, Salesforce, Kinesis): the host, and port 443 when the URL names none.
   - `mongodb+srv://host`: confirm the `_mongodb._tcp.<host>` SRV record resolves to reachable hosts and ports.
   - `s3://bucket` (S3, Iceberg Glue): the regional endpoint `s3.<region>.amazonaws.com:443`, with the region from the Store's region property.
3. **Verify credentials and settings.** Confirm the auth mode, mechanism, TLS settings, and provider-side grants/allow-lists against the Store's reference, and ask the user to confirm the credential works with their own client from a reachable machine.
4. **Escalate cluster-side network checks.** If the target and credentials work from the user's client, the failure may be DNS resolution, firewall/allow-list rules, or private network reachability from DeltaStream itself. Escalate to your cluster administrator per `SKILL.md` with the Store name and `host:port` target list so they can check DNS and TCP reachability from DeltaStream.
5. **Change one thing** with `UPDATE STORE` (step 4U), then read the status again.

Done when the Store is `ready`, or every target and credential check result is recorded and — when escalating — the hand-off message with the Store name, `host:port` targets, and `admin_contact` details has been sent per `SKILL.md`.
