# Salesforce (`HTTP`, `http.type` = `salesforce`)

**Source only.** Entity path: `object`; the object must already exist. Stream or Changelog over a Salesforce object; no Table.

| Property | Meaning |
|---|---|
| `value.format` | `json`. |
| `salesforce.cursor.field.name` | Required; an identifier (double-quoted), the field the poll advances on, e.g. `"SystemModstamp"`. |
| `salesforce.object.name` | Optional; default is the relation name. |
| `salesforce.cursor.field.type` | Optional; derived from the cursor column's type. |
| `salesforce.cursor.initial` | Optional string: where the first poll starts. |
| `salesforce.poll_interval` | Optional duration string, e.g. `'30s'`. |

```sql
CREATE STREAM "accounts" (Id VARCHAR, Name VARCHAR, "SystemModstamp" TIMESTAMP)
WITH ('value.format' = 'json', 'salesforce.cursor.field.name' = "SystemModstamp");
```

Sample the object with `print_entity` (`{"store": "<store>", "entityPath": ["<object>"], "limit": 20}`) and declare the columns you need (quote field names; Salesforce names are case-sensitive). If the planner rejects the DDL for a missing or unknown property, the `diagnostic` names it; add it and send again.
