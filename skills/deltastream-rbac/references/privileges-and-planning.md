# Privileges, Planning, and Troubleshooting

## Privileges and implications

| Privilege | Scope | Notes |
|---|---|---|
| `VIEW` | Read metadata, `LIST`/`SHOW`, `DESCRIBE`, `deltastream.sys.*`, planning lookups | Implied by `SELECT`, `INSERT`, `OPERATE`, and `MODIFY` on the same object. |
| `SELECT` | Query Managed Tables, sample Entities (`LIST ENTITIES`, `DESCRIBE ENTITY`, `print_entity`), StreamingQuery sources, user Functions, Secrets in StreamingQueries | Implies `VIEW`. |
| `INSERT` | `INSERT INTO ENTITY`, StreamingQuery sinks | Implies `VIEW`. |
| `CREATE` | `CREATE` Relations, Managed Tables, Queries, Entities, FunctionSources, Functions, Roles | Does not imply `VIEW`. |
| `OPERATE` | `TERMINATE QUERY`, `RESTART QUERY` | Implies `VIEW`. |
| `MODIFY` | `UPDATE`/`DROP` Relations, Entities, FunctionSources, Functions | Implies `VIEW`. |
| `OWNERSHIP` | Full Privileges on one exact named object | Compiles into every Privilege on that object; a wildcard `OWNERSHIP` grant grants nothing. Disallows `WITH GRANT OPTION` and cannot combine with `ALL`. |
| `ALL` | Every Privilege except `OWNERSHIP` | Expands before compilation and containment checks. |

## Grantable kinds and pattern syntax

| Kind | Pattern format | Wildcards | Notes |
|---|---|---|---|
| `Relation` | `database.schema.table` | Whole-part `*` (e.g. `sales.public.*`, `*.*.*`) | Each non-`*` part is a lowercase DNS-1123 label. |
| `Query` | `<name>` | `*` | Lowercase DNS-1123 label. |
| `Store` | `<name>` | `*` | Lowercase DNS-1123 label. |
| `SchemaRegistry` | `<name>` | `*` | Lowercase DNS-1123 label. |
| `Connection` | `<name>` | `*` | Lowercase DNS-1123 label. `CREATE`/`UPDATE`/`DROP` are `admin`-only; `VIEW` is grantable. |
| `FunctionSource` | `<name>` | `*` | Lowercase DNS-1123 label. Supports `VIEW`, `CREATE`, `MODIFY`, `ALL`, and `OWNERSHIP`. |
| `Function` | `<planned-name>` | `*` | 1-63 UTF-8 bytes, no `*` or control characters, matched exactly including case. Grant the lowercase form too when SQL resolves an uppercase Function name. |
| `Secret` | `<name>` | `*` | DNS subdomain up to 253 chars (dots allowed), matched whole. |
| `Role` | *(none)* | *(none)* | Permits only `CREATE`, with no pattern. |

**Special cases:**
- **Admin-only infrastructure writes:** `CREATE`/`UPDATE`/`DROP` on `Store`, `SchemaRegistry`, `Connection`, and `Secret` are `admin`-only. `FunctionSource` (`CREATE`/`DROP`/`LIST`/`DESCRIBE`), `VIEW` on `Store`/`SchemaRegistry`/`Connection`/`Secret`, and `SELECT` on `Secret` are grantable to custom roles. Entity operations do not use Store ownership.
- **Trigger Relations:** `GRANT SELECT` on a Trigger Relation is rejected because Triggers are write-only; `VIEW`, `INSERT`, and `OWNERSHIP` grants work normally.
- **`SHOW INVITATIONS` and `EXPORT` (`export_resource`):** `admin`-only.
- **Object cap:** any statement naming more than 64 objects is refused.

## Pattern containment (`WITH GRANT OPTION`)

A non-`admin` grantor passing privileges with `GRANT` or removing them with `REVOKE` needs either object ownership (single named object) or a grant `WITH GRANT OPTION` covering every requested privilege on a containing pattern:

- `ALL` expands to every Privilege except `OWNERSHIP` before checking containment.
- Pattern containment is evaluated part by part: `*` covers any part, a literal name covers only itself, and a `*` in the granted pattern requires a `*` in the grantor's pattern.
- `WITH GRANT OPTION` is passable only by a holder of that grant option, the Owner role, or `admin`.

## Ownership

- The role active on resource creation becomes the object's Owner role (objects without an explicit owner are owned by `admin`).
- The Owner role holds every Privilege on that object, not on unrelated objects, and still needs a grant to list or create other objects.
- Ownership changes made with `GRANT OWNERSHIP` take effect immediately on the next request.

## Scoped `LIST`/`SHOW` and `deltastream.sys.*` filtering

- Relation lists (`LIST DATABASES`, `LIST SCHEMAS`, `LIST RELATIONS`, `LIST STREAMS`, `LIST CHANGELOGS`, `LIST TABLES`, `LIST MANAGED TABLES`, `LIST TRIGGERS`), single-name object lists (`LIST STORES`, `LIST CONNECTIONS`, `LIST SECRETS`, `LIST FUNCTION_SOURCES`, `LIST FUNCTIONS`, `LIST QUERIES`, `LIST SCHEMA_REGISTRIES`), and raw `SELECT` queries on grantable `deltastream.sys.*` tables (`databases`, `schemas`, `relations`, `relation_columns`, `stores`, `connections`, `secrets`, `function_sources`, `functions`, `queries`, `schema_registries`) accept scoped grants and filter rows to granted patterns.
- `databases` and `schemas` derive visibility from segments 0 and 1 of `Relation` grants.
- Only `license` is unmapped and requires `admin` or unrestricted `VIEW` (`Relation` `*.*.*`).
- `SHOW ROLES` and `SHOW GRANTS` filter each row by visibility; `SHOW INVITATIONS` is `admin`-only. A table-limited reader holding `SELECT` on Relation patterns sees only its granted tables and may query, list, and describe nothing else.

## Relation, Function, and StreamingQuery planning checks

### Relation DDL planning
- Uses the immutable role snapshot of the declaring MCP call and checks explicit `VIEW` on every Store, SchemaRegistry, Connection (for `CREATE TRIGGER`), and Relation lookup.
- The default Store must be visible before declaration; hidden dependencies appear absent.
- Redeclaration by a different role or principal is refused.

### `CREATE FUNCTION`
- Requires `CREATE` on `Function` plus `VIEW` on its `FunctionSource`.

### StreamingQuery planning
- Transitively permits the backing `Store`, `SchemaRegistry`, and `Connection` of authorized `Relation`s (only `Relation` DDL requires explicit `VIEW` on `Store`/`SchemaRegistry`/`Connection`).
- During planning lookups, the declaring role still needs `VIEW` on every `Function` and `Secret` the planner reaches; an object the role cannot view appears absent.
- After planning, every referenced dependency (including transitive/indirect dependencies not named in the SQL) is checked:
  - each source `Relation`: `SELECT`
  - each sink `Relation`: `INSERT`
  - each user `Function`: `SELECT` (no `FunctionSource` grant needed)
  - each `Secret`: `SELECT`
- A missing Privilege rejects the query and names the object only if the role may view it.
- Queries run with the declaring role's authority: a sink reader needs no grant on the query's sources, and revoking a grant or membership does not stop a running query.

## Troubleshooting permission denials

| Symptom | Likely cause | Fix |
|---|---|---|
| `admin` calls fail closed | The Organization's `admin` role is missing or not ready | Follow **Escalation** in `SKILL.md`. |
| Dependency reported missing during `CREATE STREAM`/`CREATE FUNCTION`/`INSERT INTO` | Declaring role lacks `VIEW` on a Store or SchemaRegistry (for `Relation` DDL), `VIEW` on a `FunctionSource` (for `CREATE FUNCTION`), or `SELECT` on a `Function` or `Secret` (for `StreamingQuery`) | Grant the required Privilege (`VIEW` on Store/SchemaRegistry for Relation DDL or FunctionSource for `CREATE FUNCTION`; `SELECT` for source Relations, user Functions, and Secrets; `INSERT` for sink Relations). |
| Uppercase Function name denied in SQL | Function patterns are case-sensitive exact matches | Grant on both the planned case and lowercase Function name. |
| Machine `Client` denied everywhere or treated as a user | Missing client token signal, or client assigned to multiple roles, or calling Host endpoint | Ensure every machine token carries the configured client claim, bind the client to one non-`admin` role, and call `/<organization>/mcp`. |
| SQL write rejected for a `Client` caller | Machine callers cannot run authorization-changing writes | Run RBAC SQL writes as a `User` caller. |
| `GRANT ROLE ... TO USER` rejects `<issuer>\|<sub>` | MCP SQL accepts email addresses only | Pass the user's email address from a claimed invitation or existing role member (see step 4 of `SKILL.md`). |
| Change returned `applied, pending` and is not enforced yet | Role update is still propagating | Recheck `SHOW ROLES;` or `SHOW GRANTS` twice; if it remains pending, follow **Escalation** in `SKILL.md`. |
