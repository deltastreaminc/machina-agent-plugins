# Change a table

A Managed Table and a Relation are immutable, and the reading role's Grants name its tables. A change is a new table and a cutover, done in this order:

1. Create `<table>-v2` with the new columns, retention or shape (`deltastream-relations`).
2. Start `<table>-v2-feed` (`deltastream-streaming-queries`) with `'starting.position' = 'earliest'` on the sources to backfill, or without it for new data only.
3. Run the [validation](validation.md) checks against `<table>-v2`.
4. Update the agent doc to the new table and its tested queries, and have the Organization administrator add a `SELECT` grant on `<db>.<schema>.<table>-v2` to the reading role.
5. Terminate the old feed query, then drop the old table (`DROP MANAGED TABLE` on `drop_resource`, which deletes its rows). A table cannot be dropped while a query reads or writes it.
6. Have the administrator remove the old grant.

Dropping the last Managed Table in the Organization removes the Managed Store and every row it held: keep at least one table until the cutover is done.
