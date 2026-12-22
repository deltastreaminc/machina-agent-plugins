# DeltaStream Machina Autonomous Installation Guide

Follow these steps to configure the hosted **DeltaStream Machina** MCP server in Cline or any
MCP-compatible autonomous coding agent.

## 1. Add the Remote MCP Server

Add the following entry to the MCP settings file (cline_mcp_settings.json or equivalent):

```json
{
  "mcpServers": {
    "deltastream-machina": {
      "type": "streamable-http",
      "url": "https://app.deltastream.io/mcp"
    }
  }
}
```

## 2. Complete OAuth Sign-In

1. Trigger a connection to deltastream-machina so the host opens the OAuth 2.1 sign-in flow.
2. Sign in or create a DeltaStream Machina account.
3. If the account holds a single Organization role, tool calls default to it automatically.

## 3. Verify Connectivity

Call list_organizations on the deltastream-machina server, then run query_catalog with:

```sql
SELECT name, type, status FROM deltastream.sys."stores";
```

## 4. Available Runtime Skills

| Skill | Path | Purpose |
|---|---|---|
| `deltastream-agentic-context` | `skills/deltastream-agentic-context/SKILL.md` | Build live context tables for AI agents in DeltaStream Machina: design, populate, validate, and document continuously updated Managed Tables for real-time agent queries. |
| `deltastream-rbac` | `skills/deltastream-rbac/SKILL.md` | Manage RBAC roles and access control in DeltaStream Machina: create or drop Organization roles, grant or revoke privileges, transfer ownership, invite users, provision M2M machine clients, inspect grants, or rename Organizations. |
| `deltastream-relations` | `skills/deltastream-relations/SKILL.md` | Define data Relations and real-time triggers in DeltaStream Machina: declare Streams, Changelogs, Tables, Managed Tables, and outbound webhook Triggers over Kafka, Kinesis, CDC, or databases, sample entities, drop Relations, or export Terraform. |
| `deltastream-resource-api` | `skills/deltastream-resource-api/SKILL.md` | Use the DeltaStream Machina Resource API (REST and gRPC) and machina CLI: authenticate, list Organizations, call Organization endpoints with curl, manage Credentials, Stores, Relations, Queries, and Machine Clients, or export Terraform. |
| `deltastream-store` | `skills/deltastream-store/SKILL.md` | Connect data systems and webhook destinations in DeltaStream Machina: create, update, drop, and troubleshoot Kafka, Kinesis, CDC, warehouse, or lakehouse Stores and outbound HTTP Connections, manage Credentials, write test records, or export Terraform. |
| `deltastream-streaming-queries` | `skills/deltastream-streaming-queries/SKILL.md` | Run continuous streaming SQL in DeltaStream Machina: build real-time alerts, webhook triggers, live context feeds, and hosted Flink stream processing pipelines with INSERT INTO or Applications, debug, restart, terminate, or export Terraform. |
