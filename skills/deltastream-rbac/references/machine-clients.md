# Provision machine clients over MCP

Installations with the `machine_client_provisioning` Licensed feature and identity-provider credentials configured expose three structured MCP tools on both the Organization endpoint (`https://<host>/<organization>/mcp?roleId=admin`) and the Host endpoint (`https://<host>/mcp?roleId=admin`). When either the License feature or provider configuration is absent, the server omits all three tools and refuses calls; follow **Escalation** in `SKILL.md`.

## Caller rules

- **Admin interactive users only:** call every tool as an interactive user running with the `admin` role. Machine callers and non-`admin` roles are refused.
- **Non-`admin` binding:** `create_machine_client` binds the new M2M machine client as a `Client` member of an existing non-`admin` role (`targetRole`). Create the target role first if it does not exist; binding to `admin` is refused.
- **One-time secret:** `create_machine_client` returns `client_secret` once in the tool response and never logs it. Pass it directly to the caller or secret store; `list_machine_clients` never returns `client_secret`.
- **Organization isolation:** `list_machine_clients` and `drop_machine_client` verify Organization ownership, so an admin in one Organization cannot see or revoke clients in another.

## Tools

| Tool | Inputs | Returns |
| --- | --- | --- |
| `create_machine_client` | `name` (DNS-1123 label), `targetRole` (existing non-`admin` role name) | `client_id`, `display_name`, `client_secret` (once), `role`, `created_at` |
| `list_machine_clients` | none | `machine_clients`: array of `{client_id, display_name, role, created_at}` |
| `drop_machine_client` | `client` (`client_id` or display name in the Organization) | `client`, `outcome` (`deleted`) |

## Workflow

1. Confirm the target non-`admin` role exists in the Organization (`query_catalog` with `LIST ROLES;`).
2. Call `create_machine_client` with `name` and `targetRole`. Hand `client_id` and `client_secret` to the caller once.
3. Call `list_machine_clients` to audit active machine clients and their bound roles in the Organization.
4. Call `drop_machine_client` with `client` (prefer `client_id` if names could be ambiguous) to revoke the M2M application and remove its role memberships.

**Done when** `list_machine_clients` reflects the expected client set and any newly created `client_secret` has been delivered to the caller without being stored in repo files or logs.
