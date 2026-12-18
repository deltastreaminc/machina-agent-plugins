# DeltaStream Machina Agent Plugins

Real-time triggers, live context tables, and continuous streaming SQL over Kafka, Kinesis, CDC, and databases with DeltaStream Machina.

- **Hosted MCP Endpoint:** `https://app.deltastream.io/mcp` (Streamable HTTP + OAuth)
- **Bundle Version:** `0.1.0`
- **Homepage:** https://app.deltastream.io
- **Support:** support@deltastream.io

## Quickstart

### Claude Code

Add the plugin marketplace from this repository and install deltastream-machina, or connect directly
to the hosted MCP endpoint:

```bash
claude mcp add --transport http deltastream-machina https://app.deltastream.io/mcp
```

### Cursor

Install **DeltaStream Machina** from the Cursor Marketplace, or add the server to .cursor/mcp.json:

```json
{
  "mcpServers": {
    "deltastream-machina": {
      "url": "https://app.deltastream.io/mcp"
    }
  }
}
```

### Kiro

Install the **DeltaStream Machina** Kiro Power backed by plugin.json, mcp.json, and dev.kiro/INSTRUCTIONS.md.

### GitHub Copilot

Install from .github/plugin/marketplace.json or configure the remote HTTP MCP server at `https://app.deltastream.io/mcp`.

### Gemini CLI

```bash
gemini extensions install https://github.com/deltastreaminc/machina-agent-plugins
```

### OpenAI ChatGPT and Codex

Install the **DeltaStream Machina** connector using openai-plugin/plugin.json targeting `https://app.deltastream.io/mcp`.

### Cline

See [llms-install.md](llms-install.md) for autonomous Cline installation instructions.

## Included Runtime Skills

| Skill | Path | Purpose |
|---|---|---|
| `deltastream-agentic-context` | `skills/deltastream-agentic-context/SKILL.md` | Build live context tables for AI agents in DeltaStream Machina: design, populate, validate, and document continuously updated Managed Tables for real-time agent queries. |
| `deltastream-rbac` | `skills/deltastream-rbac/SKILL.md` | Manage RBAC roles and access control in DeltaStream Machina: create or drop Organization roles, grant or revoke privileges, transfer ownership, invite users, provision M2M machine clients, inspect grants, or rename Organizations. |
| `deltastream-relations` | `skills/deltastream-relations/SKILL.md` | Define data Relations and real-time triggers in DeltaStream Machina: declare Streams, Changelogs, Tables, Managed Tables, and outbound webhook Triggers over Kafka, Kinesis, CDC, or databases, sample entities, drop Relations, or export Terraform. |
| `deltastream-resource-api` | `skills/deltastream-resource-api/SKILL.md` | Use the DeltaStream Machina Resource API (REST and gRPC) and machina CLI: authenticate, list Organizations, call Organization endpoints with curl, manage Credentials, Stores, Relations, Queries, and Machine Clients, or export Terraform. |
| `deltastream-store` | `skills/deltastream-store/SKILL.md` | Connect data systems and webhook destinations in DeltaStream Machina: create, update, drop, and troubleshoot Kafka, Kinesis, CDC, warehouse, or lakehouse Stores and outbound HTTP Connections, manage Credentials, write test records, or export Terraform. |
| `deltastream-streaming-queries` | `skills/deltastream-streaming-queries/SKILL.md` | Run continuous streaming SQL in DeltaStream Machina: build real-time alerts, webhook triggers, live context feeds, and hosted Flink stream processing pipelines with INSERT INTO or Applications, debug, restart, terminate, or export Terraform. |

## License

Licensed under Apache-2.0.
