---
name: deltastream-resource-api
description: "Use the DeltaStream Machina Resource API (REST and gRPC) and machina CLI: authenticate, list Organizations, call Organization endpoints with curl, manage Credentials, Stores, Relations, Queries, and Machine Clients, or export Terraform."
---

# Use the DeltaStream Resource API and `machina` CLI

DeltaStream Machina exposes a typed **Resource API** over **REST** (top-level Organization discovery at `/api/v1/organizations` and Organization-scoped paths under `/api/v1/organizations/<organization>/...`, where `<organization>` is the **Organization ID**) and **gRPC** (HTTP/2 on the same host and port), plus the **`machina` CLI** built on top of it. Having the user run Resource API or `machina` commands locally (rather than through an agent tool) keeps secret values off the LLM chat transcript; in particular, secret-returning operations such as `machina client create` (`POST /machine-clients`) print the new `client_secret` once to stdout, so the user must run them locally and never paste their output into chat.

## 1. Check enabled features

Check which Resource API capabilities are enabled through MCP `query_catalog`:

```sql
SELECT name, enabled FROM deltastream.sys."features";
```

Look for `resource_api = true` (Resource API and `machina` CLI serving) and `api_credential_writes = true` (write-only Credential endpoints). If a required feature is disabled, escalate to the cluster administrator:

```sql
SELECT email, slack, url, note FROM deltastream.sys."admin_contact";
```

**Done when** the required feature flags are `true`, or the hand-off message names the disabled feature and includes any non-empty `email`, `slack`, `url`, and `note` fields (or states no admin contact is configured).

## 2. Authentication and headers

Every REST and gRPC request requires a `Bearer` token matching the server's configured authentication mode:

- **User OIDC:** OAuth2 access token issued for the user-facing audience (`https://<host>/`).
- **M2M `Client` (OAuth2 client credentials):** access token issued for the configured machine-client audience (or the server's default OIDC audience when no separate client audience is set).
- **Local auth (dev/single-tenant):** the installation's configured static bearer token (not OAuth2).

| Header / Metadata | Required? | Purpose |
| --- | --- | --- |
| `Authorization: Bearer <token>` | Always | Bearer token for User OIDC, M2M `Client`, or local static-token auth |
| `X-Deltastream-Role: <role>` | `User` callers on Organization-scoped paths | Active role name (for example `admin`); omit for `GET /api/v1/organizations` and for M2M `Client` callers, which run as their single bound non-`admin` role |
| `Content-Type: application/json` | Requests with body | Protobuf JSON encoding (camelCase field names) |
| `If-Match: <etag>` | Required on `PATCH` unless body carries `etag` | Concurrency token for `UpdateStore` and `UpdateSchemaRegistry`; omitting both returns HTTP `400 InvalidArgument`, and any `FailedPrecondition` (including a stale ETag) returns HTTP `412 Precondition Failed` |

- **RBAC:** The Resource API enforces the same role policy as MCP. Credential writes (`POST`/`PUT`/`DELETE` on `/credentials`), Store writes, and Machine Client management are **`admin`-only**; M2M `Client` callers cannot hold `admin`. `GET /credentials` (metadata only, never values) is readable by Organization members.
- **Browser origins (CORS):** Requests carrying an `Origin` header require their exact origin to be allowed by the cluster administrator (otherwise `403`). Non-browser clients (`curl`, `machina`, SDKs) send no `Origin` header.

## 3. `machina` CLI (preferred for local workflows)

When the Resource API is enabled, the server also serves the version-matched, signed `machina` CLI directly (no external internet access required):

```bash
# Install from your server (verifies SHA-256 and clears macOS quarantine)
curl -fsSL "https://<host>/downloads/cli/install.sh" | sh

# Later, check for or install a newer CLI version from the active server
machina upgrade --check
machina upgrade
```

Browse all platform archives and checksums at `GET https://<host>/downloads/cli/index.json` and `GET https://<host>/downloads/cli/SHA256SUMS`.

```bash
# Browser login (--organization is optional; auto-selects when one Organization is accessible)
machina login --server https://<host>

# Device login
machina login --server https://<host> --device

# Manual browser URL (pass --organization <org-id-or-name> to skip the picker when you have multiple)
machina login --server https://<host> --no-browser

# List accessible Organizations (alias: org; supports -o table|json|yaml)
machina organization list
machina org list -o json

# Credentials (write-only; values never returned)
machina credential create <name> --from-literal username=<USER> --from-literal password=<PASS>
machina credential create <name> --from-literal username=<USER> --from-file private_key=./rsa_key.p8
machina credential list
machina credential update <name> --from-literal username=<USER> --from-literal password=<NEW_PASS>
machina credential drop <name>

# Stores (combined Credential + Store creation, or standalone)
machina store create -f store.yaml --credential-name <name> --from-literal username=<USER> --from-literal password=<PASS>
machina store list
machina store update <store> --credential-name <name> --from-literal username=<USER> --from-literal password=<NEW_PASS>
machina store drop <store>

# Workload Secrets and Machine Clients (user runs `client create` locally — prints client_secret once to stdout)
machina workload-secret create <name> --secret-ref <credential>/<key>
machina workload-secret list
machina workload-secret drop <name>
machina client create --name <name> --role <non-admin-role>
machina client list
machina client drop <name>
```

Choosing a `machina login` mode:

- **Browser login (default):** opens a local browser for OIDC PKCE loopback login.
- **Device login (`--device`):** uses the RFC 8628 Device Authorization Grant for SSH, VM, or headless hosts; prints a verification URL and user code to complete sign-in on another device. Requires the IdP to advertise `device_authorization_endpoint` and enable Device Code for the CLI client (configured by the cluster administrator). When unsupported, `machina` exits with an error directing you to `--no-browser` or `--auth-mode m2m`.
- **Manual browser URL (`--no-browser`):** keeps loopback PKCE and prints the authorize URL without opening a browser; use when the IdP lacks Device Code (forward the ephemeral loopback port from `redirect_uri` over SSH, or replay the single-use `127.0.0.1` callback URL on the remote host).
- **Non-interactive auth (`--auth-mode m2m` / `--auth-mode local`):** authenticates with OAuth2 client credentials (`m2m`) or a static bearer token via `MACHINA_TOKEN` (`local`).

Organization selection (`--organization` is optional):

- **`machina login`:** when `--organization` is omitted, `machina` queries `OrganizationService.ListOrganizations` (REST `GET /api/v1/organizations`) after saving your token. If one Organization is accessible, its **Organization ID** is saved to the profile automatically. When multiple Organizations are accessible, an interactive TTY with `-o table` presents a picker showing `<name> (<id>)`, while non-TTY or `-o json`/`yaml` prints the accessible Organizations to stderr. Pass `--organization <org-id-or-name>` (or `MACHINA_ORGANIZATION`) to select one directly; a unique Organization name is resolved and saved as its canonical **Organization ID**.
- **Resource API commands (`store`, `credential`, `connection`, `client`, `workload-secret`):** when `--organization`, `MACHINA_ORGANIZATION`, and the profile's `organization` are all unset, `machina` ephemerally defaults to your sole accessible **Organization ID** (without mutating the saved profile), or fails listing accessible Organizations if you have multiple. When set to a unique Organization name, `machina` resolves it to the canonical **Organization ID** (exact Organization ID matches always take precedence, and ambiguous names fail listing the conflicting IDs).

Global flags: `-p/--profile`, `--server` (`MACHINA_SERVER`), `--organization` (`MACHINA_ORGANIZATION`, Organization ID or unique Organization name), `-o/--output` (`table`, `json`, `yaml`).

## 4. `curl` pattern and endpoint catalog

Use `curl --fail-with-body -sS` (preserves JSON error details on `4xx`/`5xx`), keep the `Authorization` header in a `0600` curl config file (`-K auth.curl`), and read request bodies from a `0600` JSON file (`--data-binary @payload.json`) so neither bearer tokens nor credential values appear in process arguments or shell history. To discover your **Organization ID** (`id`) and **Organization name** (`name`), call `GET https://<host>/api/v1/organizations` with only `-K auth.curl` (no `X-Deltastream-Role` required):

```bash
# auth.curl (chmod 600):
#   header = "Authorization: Bearer <TOKEN>"
# payload.json (chmod 600):
#   {"name":"kafka-credentials","data":{"username":"<USER>","password":"<PASS>"}}

curl --fail-with-body -sS -K auth.curl -X POST \
  "https://<host>/api/v1/organizations/<organization>/credentials" \
  -H "X-Deltastream-Role: admin" \
  -H "Content-Type: application/json" \
  --data-binary @payload.json
```

Load [endpoints](references/endpoints.md) for a quick endpoint summary, or fetch the live OpenAPI schema directly from `GET https://<host>/api/v1/openapi.json` (unauthenticated when `resource_api` is enabled) for exact request/response schemas.
