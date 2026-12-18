# The agent doc and the access hand-off

## Agent doc

One Markdown file for the people and agents that read the tables; default `agent-context.md` in the working directory, or the path the user names. It is the only place column meaning lives. Contents:

1. **Purpose.** One paragraph: what questions the context answers.
2. **How to read.** Use `query_managed_table` on the Organization endpoint (`https://<host>/<organization>/mcp?roleId=<role>`) or the Host endpoint (`https://<host>/mcp?roleId=<role>`), following the endpoint and dialect rules in [validation](validation.md).
3. **Table catalog.** For each table:
   - name (`"db"."schema"."table"`), what one row means, shape (upsert or append), key
   - columns with units and sentinel values (`0` or `''` means missing)
   - freshness: the `event_time_ms` column, and the lag measured in validation
   - retention, if any
4. **Question to query.** For each question, the tested read query, with an example answer.
5. **Known limits.** What is unverified, what the pipeline does not cover, and the sources behind each table.

Every query in the doc is one that passed validation check 4.

## Access hand-off

The skill never changes access. Give the user this block for the Organization administrator; the `deltastream-rbac` skill covers role management:

```
Create a role in <organization> (the deltastream-rbac skill) and make the reading agent's client a member:
  grants: SELECT on Relation <db>.<schema>.<table1>
          SELECT on Relation <db>.<schema>.<table2>
  members: {kind: Client, issuer: <token iss>, clientID: <the agent's client ID>}
```

One grant per table. Each name part is a DNS-1123 label or a whole-part `*` (`<db>.<schema>.*`); prefer named tables so the agent sees only what the doc lists. Wait for the role to become active. A machine may omit the role and uses its binding; naming a different role is rejected. `LIST` and `SHOW MANAGED TABLES` expose only matching tables. A new table later needs its grant added.
