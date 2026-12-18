# PostgreSQL endpoint

Standard PostgreSQL clients (`psql` 18+, Go `pgx` v5, Python `psycopg` 3.4+) can run read-only Snapshot `SELECT` queries over Managed Tables and inspect `deltastream.sys.*` System tables directly against the API server on TCP port `5432`.

- **Mandatory TLS:** accepts classic `SSLRequest` (`sslnegotiation=postgres`) and PostgreSQL 17+ direct TLS (`sslnegotiation=direct`, ALPN `postgresql`); plaintext connections are rejected before authentication.
- **Connection parameters:** `database` is the target Organization; `user` is the Active role (a Namespace role; Machine callers name their single bound role).
- **Authentication:** matches the installation's MCP authentication mode:
  - **OIDC:** PostgreSQL 18 SASL `OAUTHBEARER` (RFC 7628).
  - **Local:** `AuthenticationCleartextPassword` carrying the static local token:
    ```sh
    PGPASSWORD="$(machina auth token)" psql "host=<host> port=5432 dbname=<organization> user=<role> sslmode=require"
    ```
- **Query rules:** Simple Query (`SELECT`) only. Managed Table queries stream rows without `query_managed_table`'s 128 KiB JSON cap (`LIMIT` is optional when streaming; still use fully qualified double-quoted `"database"."schema"."table"` names). System tables (`deltastream.sys.*`) apply the same Organization scoping and `visible_objects` filtering as MCP `query_catalog`.
