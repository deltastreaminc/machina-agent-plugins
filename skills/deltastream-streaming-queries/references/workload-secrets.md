# WorkloadSecrets for functions

Use this when a user-defined function or built-in decision function ([decision-models](decision-models.md)) needs a runtime value such as an API token, stored spec, or decryption keyset. A **WorkloadSecret** points at one key of a write-only **Credential** in the Organization and carries no value; a Store credential is a different object (`deltastream-store`). `CREATE SECRET`, `DROP SECRET`, and Credential writes are `admin`-only (`VIEW` and `SELECT` on `Secret` are grantable to custom roles). The role table and permission-error handling are in [user-defined-functions](user-defined-functions.md).

## 1. Create the Credential

Credential writes require `api_credential_writes = true` (for `machina` CLI / Resource API) or `mcp_credential_writes = true` (for MCP) in `deltastream.sys."features"`. If neither is enabled, follow **Escalation** in `SKILL.md`.

Have the user create a write-only Credential holding the key-value pair using their preferred path (keeping secret values out of chat and shell history whenever possible; see `deltastream-resource-api` or `deltastream-store` for details):

- **`machina` CLI (preferred, local):**
  ```bash
  # Prompt hidden and pipe without a trailing newline (keeps the secret out of shell history and process arguments):
  read -rs -p "Secret value: " VALUE && echo
  printf %s "$VALUE" | machina credential create <credential> --from-file <key>=-
  unset VALUE
  # Or read from a file (such as a JSON spec or keyset):
  machina credential create <credential> --from-file <key>=./value.txt
  ```
- **Resource API (REST):** `POST /api/v1/organizations/<organization>/credentials` with `{"name":"<credential>","data":{"<key>":"<value>"}}` (see `deltastream-resource-api`).
- **MCP:** `create_credential` (when `mcp_credential_writes = true` and the user accepts sending the value through MCP).

Credential names are DNS-1123 labels (lowercase letters, digits, and `-`, max 53 chars).

Done when the Credential is created and listed by `machina credential list` or `GET /api/v1/organizations/<organization>/credentials`.

## 2. Create the WorkloadSecret

```sql
CREATE SECRET "<name>" WITH ('type'=GENERIC_STRING, 'secret_ref'='<credential>/<key>');
```

`'secret_ref'` names the Credential and key; `'description'` is optional. The name is double-quoted.

Done when `DESCRIBE SECRET "<name>";` shows `status` = `ready`. Otherwise read `status_message` first.

## 3. Select it in a query

A query reads its secrets through `udf.secrets.name`, naming Ready WorkloadSecrets:

```sql
QUERY WITH ('udf.secrets.name' = 'a,b')
```

## Rotate

Update the Credential using `printf %s "$VALUE" | machina credential update <credential> --from-file <key>=-` (prompting with `read -rs` and `unset VALUE` as above, or `--from-file <key>=./value.txt`), `PUT /api/v1/organizations/<organization>/credentials/<credential>`, or MCP `update_credential`. Both `machina credential update` and `PUT /credentials/<name>` replace the full `data` map, so include every key the Credential must keep. A rotated value is a dependency change: queries that use it restart through a savepoint. Done when each such query shows `current_state` = `running`.

## Drop

```sql
DROP SECRET "<name>";
```

Sent on `drop_resource` after the queries that use the secret are terminated. It removes the WorkloadSecret and leaves the Credential, which the user can remove with `machina credential drop <credential>`, `DELETE /api/v1/organizations/<organization>/credentials/<credential>`, or MCP `drop_credential`. Done when `LIST SECRETS;` no longer shows the name.
