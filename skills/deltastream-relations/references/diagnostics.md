# Rejected or failing Relation DDL

| Diagnostic or symptom | Cause | Fix |
|---|---|---|
| `value.format "<x>" is not supported for <Kind> Stores; supported: ...` | Format outside the Store's list | Use a listed format (Store reference). |
| Name is not a DNS-1123 label | `_`, capitals or over 63 characters in a database, schema, Store or Relation name | Rename. |
| Partition, replica or shard count mismatch | The DDL's counts differ from the existing topic or stream | `DESCRIBE ENTITY` and copy its counts. |
| Missing or unknown property | A required property is absent or misspelled | Compare with the Store's reference. |
| Entity not found (S3, Oracle, MongoDB collections, Salesforce, Unity) | These Stores' entities must already exist | Create it at the source, or correct the path properties. |
| Not a direct declaration / `AS SELECT is not supported` | More than one statement, or a statement that selects or inserts data (including standalone `CREATE TRIGGER ... AS SELECT`, CSAS, CTAS) | Send exactly one `CREATE` DDL (for Triggers, run `CREATE TRIGGER` followed by `INSERT INTO`). |
| `storeName must not be supplied for CREATE TRIGGER` | `storeName` passed to `create_resource` for a Trigger | Omit `storeName` and specify `'connection' = '<name>'` in `WITH (...)`. |
| Same name already exists with different DDL | A Relation of that name exists | `DROP` it, then create again. |
| Relation stays `pending` | Store not `ready`, Schema Registry not ready (Avro), or a Managed Table awaiting Managed Store provisioning | Check the Store (SKILL step 0); for the others, [kafka](kafka.md) and [managed-table](managed-table.md). |
| `state` `errored`, `error_messages` starts with `LicenseLimit:` | The License limit blocks the Relation | Free capacity, or escalate to your cluster administrator per `SKILL.md` to install a License with a higher limit. |
| Not authorized | Caller's selected role lacks the required grants | Stop; ask your Organization administrator to grant the needed privileges to the role (or add you to the `admin` role). |

## Planning RBAC and immutability

Relation planning uses the role named on the declaring MCP call. That role needs `VIEW` on every Store, Schema Registry, Connection (for `CREATE TRIGGER`), and Relation the planner looks up; an inaccessible dependency looks like a missing one, and the default Store must also be visible before declaration. The recorded role is immutable, so a retry by a different principal or role is refused rather than taking over the existing Relation. Removing a role prevents its next planning, without stopping an already accepted plan.
