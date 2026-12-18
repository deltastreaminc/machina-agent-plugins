# Application

An Application runs several statements as **one job**. A source shared by several statements is read once, and an intermediate result can be named and reused. It is one streaming query: one name, one version, terminated and resumed as a unit. A planning failure starts none of its statements, and a runtime failure fails all of them.

```sql
BEGIN APPLICATION sales
CREATE VIRTUAL STREAM "virtual"."public"."filtered-orders" AS
  SELECT order_id, amount FROM "analytics"."public"."orders" WHERE amount > 100;
INSERT INTO "analytics"."public"."large-orders"
  SELECT order_id, amount FROM "virtual"."public"."filtered-orders";
INSERT INTO "analytics"."public"."audit"
  SELECT order_id, amount FROM "virtual"."public"."filtered-orders";
END APPLICATION WITH ('query.name' = 'sales');
```

## What the body holds

Two statement kinds, each ending with `;`, in dependency order (define before use):

1. `INSERT INTO "db"."schema"."sink" ... SELECT ...;`
2. `CREATE VIRTUAL STREAM | CREATE VIRTUAL CHANGELOG "virtual"."public"."<name>" AS SELECT ...;`

A **virtual relation** is private to the Application: it lives in the `virtual.public` logical scope, has no topic or table, and is referenced only by later statements of the same Application. Name it `"virtual"."public"."<label>"`; a virtual relation has no column list (the SELECT defines it). Starting positions and `enable.upsert.mode` belong on persistent sources, not on virtual relations.

Every persistent source and sink is an existing Ready Relation (SKILL step 0), fully qualified.

## Name and properties

`BEGIN APPLICATION <name>`: a DNS-1123 label. `END APPLICATION WITH ('query.name' = '<name>', ...)` carries the query properties; `query.name` and `resume.from.query.id` apply to the whole Application. Statements inside the body carry no query properties of their own.

## When to use it

Use an Application when two or more sinks read the same source, or when one intermediate result (a filter, a join) feeds several `INSERT INTO`s. A single `INSERT INTO` stays an `INSERT INTO`.
