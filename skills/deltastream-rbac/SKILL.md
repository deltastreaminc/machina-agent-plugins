---
name: deltastream-rbac
description: "Manage RBAC roles and access control in DeltaStream Machina: create or drop Organization roles, grant or revoke privileges, transfer ownership, invite users, provision M2M machine clients, inspect grants, or rename Organizations."
---

# Manage DeltaStream Organization RBAC

Every role except `admin` is a custom role; any DNS-1123 name is valid (`agent`, `developer`, and `read-only` are ordinary custom role names).

- **`admin` role:** grants full authority over the Organization, allows only `User` members (never `Client`), cannot be created, dropped, or granted/revoked object privileges via SQL, and rejects removing its last `User` member.
- **Machine `Client` callers:** bind to at most one non-`admin` role per Organization, connect only to Organization endpoints (where they may omit their bound role), and cannot run authorization-changing SQL writes (they can still create and own objects). A `User` acting through an agent keeps its authority.
- **SQL authorization writes** (`CREATE ROLE`, `DROP ROLE`, `GRANT`, `REVOKE`, `GRANT ROLE`, `REVOKE ROLE`, `GRANT OWNERSHIP`, `INVITE USER`, `DROP INVITATION`) require `sql_authorization_writes = true` and a `User` caller.

## 0. Prerequisite: MCP and active role

Connect to the Host endpoint (`https://<host>/mcp?roleId=<role>`) or the target Organization endpoint (`https://<host>/<organization>/mcp?roleId=<role>`). Every call runs as one held role selected via `?roleId=<role>` on the connector URL or the `role` tool argument (the argument wins); when a user omits both and holds exactly one role in the resolved Organization, the server defaults to that sole role. Verify access on `query_catalog`:

```sql
SHOW ROLES;
SELECT name, enabled FROM deltastream.sys."features" WHERE name = 'sql_authorization_writes';
```

**Done when** both queries succeed. When a call names no role, the error lists roles held through membership and claimed invitations. Choose the write path from `sql_authorization_writes`:

- **`enabled = true`:** run the MCP SQL statements in steps 2–6.
- **`enabled = false`:** SQL role, grant, membership, and invitation writes (steps 2–6) are disabled on this installation — stop and follow **Escalation** for those. Read-only inspection (step 1) and Organization renaming (step 7) still work.

## 1. Inspect roles, grants, and invitations

Run read-only queries on `query_catalog` (`LIST` and `SHOW` are interchangeable):

```sql
SHOW ROLES;
SHOW GRANTS TO ROLE "<role>";
SHOW GRANTS ON RELATION "<db>"."<schema>"."<table>";
SHOW INVITATIONS;
```

- Grant rows include `status` and the policy `revision`; roles and grants the caller cannot view are hidden.
- `SHOW GRANTS ON ROLE "<role>"` never lists Role `CREATE` grants because they apply to the `Role` type with no pattern; run `SHOW GRANTS TO ROLE "<grantee>"` to see them.
- `SHOW INVITATIONS` is Organization `admin`-only and displays `email` (never internal `issuer` or `subject`), and `SHOW ROLES` and `SHOW GRANTS` never expose `issuer` or `subject`.

## 2. Create and drop roles

```sql
-- create_resource
CREATE ROLE "<role>";

-- drop_resource
DROP ROLE "<role>";
```

- Role names are DNS-1123 labels (1-63 lowercase letters, digits, `-`, starting and ending alphanumeric).
- `CREATE ROLE` requires `CREATE` on `Role` or `admin`. The creating role becomes the Owner role of the new role.
- `DROP ROLE` requires the Owner role of the role or `admin`. A role that owns any resource cannot be dropped.
- Dropping a role removes it from invitations and expires pending invitations left with no roles. Before reusing a dropped role name, drop its invitations or wait for automatic cleanup so existing invitations do not re-attach.

**Done when** the call reports `active at revision` and `SHOW ROLES;` reflects the created or dropped role.

## 3. Grant and revoke privileges

Run on `modify_resource`:

```sql
GRANT SELECT, INSERT ON RELATION "<db>"."<schema>"."<table>" TO ROLE "<role>" [WITH GRANT OPTION];
GRANT VIEW ON STORE "<store>" TO ROLE "<role>";
GRANT VIEW ON CONNECTION "<connection>" TO ROLE "<role>";
GRANT CREATE ON ROLE TO ROLE "<role>" [WITH GRANT OPTION];

REVOKE [GRANT OPTION FOR] SELECT ON RELATION "<db>"."<schema>"."<table>" FROM ROLE "<role>";
```

- **Authority:** requires the object's Owner role (for one named object), a matching grant `WITH GRANT OPTION` on a containing pattern, or `admin`. `WITH GRANT OPTION` is supported on every Privilege except `OWNERSHIP`.
- **Guards:** self-grant is denied. `GRANT SELECT` is rejected on Trigger Relations (Triggers are write-only; grant `VIEW`, `INSERT`, or `OWNERSHIP` instead).
- **Revocation:** `REVOKE` affects only that entry and never cascades to downstream grants.

**Done when** the call reports `active at revision` and `SHOW GRANTS TO ROLE "<role>";` shows the updated privileges.

## 4. Assign and remove role members

Run on `modify_resource`:

```sql
-- People (email-only; rejects raw <issuer>|<sub>)
GRANT ROLE "<role>" TO USER '<email>';
REVOKE ROLE "<role>" FROM USER '<email>';

-- Machine clients (non-admin roles only)
GRANT ROLE "<role>" TO CLIENT '[<issuer>|]<client-id>';
REVOKE ROLE "<role>" FROM CLIENT '[<issuer>|]<client-id>';
```

- **Authority:** requires the Owner role of `<role>` or `admin` (only Organization `admin` may manage `admin` membership).
- **User resolution:** MCP SQL resolves `<email>` from claimed invitations or existing role members in the Organization. Revoking a user from all roles and dropping their invitation removes their email metadata. If a member has no recorded email address, follow **Escalation**.
- **Guards:** `GRANT ROLE` cannot add a role to itself or assign the caller's own exact User or Client principal (an Owner role may still assign the role to a second identity or client). `REVOKE ROLE` never stops a running query.

**Done when** the call reports `active at revision` and `SHOW ROLES;` / `SHOW GRANTS TO ROLE "<role>";` reflects the membership change.

## 5. Transfer ownership

Run on `modify_resource`:

```sql
GRANT OWNERSHIP ON <kind> <name> TO ROLE "<role>";
```

- Ownable kinds: `Relation`, `Query`, `Store`, `SchemaRegistry`, `Connection`, `FunctionSource`, `Function`, `Secret`, `Role`.
- Requires the object's current Owner role or `admin`. Takes effect immediately (the previous Owner role loses owner privileges at once), leaves existing grants unchanged, and refuses transfer to a role that does not exist or is not viewable.
- Running `GRANT OWNERSHIP` as `admin` converges any split-ownership state.
- Owning a role does not confer its privileges. `FunctionSource` (`CREATE`/`DROP`/`LIST`/`DESCRIBE`), `VIEW` on `Store`/`SchemaRegistry`/`Connection`/`Secret`, and `SELECT` on `Secret` are grantable to custom roles; `CREATE`/`UPDATE`/`DROP` on `Store`, `SchemaRegistry`, `Connection`, and `Secret` are `admin`-only. Entity operations do not use Store ownership.

**Done when** the call reports `transferred` and `SHOW GRANTS ON <kind> <name>;` (or `SHOW ROLES;` for a role) confirms the new Owner role.

## 6. Invite users by email

Pre-register a person before their first login:

```sql
-- create_resource
INVITE USER "alice@example.com" WITH ('roles' = (analyst, reader), 'issuer' = 'https://<domain>/', 'expires' = '7d');

-- drop_resource
DROP INVITATION "alice@example.com";
```

- `'issuer'` defaults to the sole trusted issuer when only one is configured and is required when multiple issuers are trusted. `'expires'` defaults to `'7d'`.
- **Authority:** requires Organization `admin` or the Owner role of every named role. Only `admin` may invite into `admin` (`'roles' = (admin)`).
- Inviting an existing member is rejected; re-inviting a pending email replaces its roles and issuer.
- **Claiming:** on first verified login from the matching issuer (`email_verified` boolean `true` or exact string `"true"`, or a configured exempt subject prefix when `email_verified` is absent), the user's invited roles take effect immediately and are promoted into role membership automatically with no access gap.
- `DROP INVITATION` withdraws a pending invitation; once promoted into role membership, manage access with `REVOKE ROLE`.

**Done when** the call succeeds and `SHOW INVITATIONS;` reflects the created or dropped invitation.

## 7. Rename an Organization

Run on `modify_resource` as Organization `admin` (works at both the Host endpoint and Organization endpoints; does not require `sql_authorization_writes`):

```sql
ALTER ORGANIZATION RENAME TO "<name>";
```

- `<name>` is a DNS-1123 label (1-63 lowercase letters, digits, `-`, starting and ending alphanumeric; unquoted names fold to lowercase, double-quote names containing `-`).
- Organization names are mutable and non-unique while the Organization ID stays immutable. On the Host endpoint, `list_organizations` returns `{id, name}` for each accessible Organization and the `organization` argument accepts either name or ID (an accessible ID takes precedence; a name shared by multiple accessible Organizations returns an error listing the conflicting IDs).

**Done when** the call reports `updated` and (on the Host endpoint) `list_organizations` shows the new name.

## 8. Rollout status and references

- An accepted role or grant write reports `active at revision ...` once enforced; ownership transfer reports `transferred`. If a write reports `applied, pending`, recheck `SHOW ROLES;` or `SHOW GRANTS` twice; if it remains pending, follow **Escalation**. Concurrent writes use optimistic concurrency with bounded retries and return a busy/retry error if contention persists.
- **Privileges, pattern syntax, planning requirements, and permission denials:** load [privileges-and-planning](references/privileges-and-planning.md).
- **Provision, list, or drop M2M machine clients over MCP (`create_machine_client`, `list_machine_clients`, `drop_machine_client`):** load [machine-clients](references/machine-clients.md).

## Escalation

When a task requires cluster-administrator action (such as disabled `sql_authorization_writes`, an email-less member, a missing `admin` role, unconfigured machine-client provisioning, or a stuck pending role change), query `query_catalog`:

```sql
SELECT email, slack, url, note FROM deltastream.sys."admin_contact";
```

**Done when** the hand-off message names the blocked request and includes any non-empty `email`, `slack`, `url`, and `note` fields, or states no admin contact is configured.
