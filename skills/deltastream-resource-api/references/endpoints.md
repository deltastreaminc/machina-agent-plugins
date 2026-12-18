# Resource API endpoint catalog

Organization discovery is served at `https://<host>/api/v1/organizations`; all other endpoints are Organization-scoped under `https://<host>/api/v1/organizations/{organization}/...` (where `{organization}` is the **Organization ID**). Every service is also exposed over gRPC (`io.deltastream.protobuf.rpc.resource_api.v1.*`) on the same host and port.

- **Pagination:** Organization-scoped list endpoints accept `?page_size=<n>&page_token=<token>` and return `nextPageToken` when more items exist.
- **ETags:** `GET` on Stores and Schema Registries returns an `ETag` response header (and `etag` field). `PATCH` requires either `If-Match: <etag>` or `etag` in the request body (omitting both returns HTTP `400 InvalidArgument`).
- **Status codes:** `CreateCredential` returns `201 Created`; other `Create*`, `Get*`, `List*`, `Update*`, and `Delete*` endpoints return `201` or `200` per service. Any gRPC `FailedPrecondition` (including a stale `If-Match` ETag or deleting a referenced Credential) maps to HTTP `412 Precondition Failed` with JSON `{"code": 9, "message": "..."}`; other errors use standard gRPC-Gateway HTTP mappings (`400`, `401`, `403`, `404`, `409`, `501`).

## Organizations (`OrganizationService`)

Available whenever `resource_api = true`. Requires only `Authorization: Bearer <token>` (OIDC User, M2M `Client`, or Local static token) — **no `X-Deltastream-Role` header is required**. Returns Organizations the caller can access, sorted by `id`, with each entry containing its **Organization ID** (`id`) and **Organization name** (`name`, falling back to `id` when unset).

| Operation | Method | Path | Response |
| --- | --- | --- | --- |
| List Organizations | `GET` | `/api/v1/organizations` | `{"organizations":[{"id":"<org-id>","name":"<org-name>"}]}` |

## Credentials (`CredentialService`)

Requires `api_credential_writes = true` in `deltastream.sys."features"`. Writes are `admin`-only; values are never returned or logged.

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| Create Credential | `POST` | `/api/v1/organizations/{organization}/credentials` | `{"name":"<label>","data":{"<k>":"<v>"}}` |
| List Credentials | `GET` | `/api/v1/organizations/{organization}/credentials` | — |
| Replace Credential | `PUT` | `/api/v1/organizations/{organization}/credentials/{name}` | `{"data":{"<k>":"<v>"}}` |
| Delete Credential | `DELETE` | `/api/v1/organizations/{organization}/credentials/{name}` | — |

Constraints: `name` is a DNS-1123 label (max 53 chars); `data` is a non-empty map of valid Credential keys to UTF-8 strings (max 512 KiB total). `PUT` and `DELETE` operate only on API-managed Credentials and refuse removing keys or Credentials still referenced by a Store, SchemaRegistry, or WorkloadSecret.

## Stores (`StoreService`)

Writes are `admin`-only; `GET`/`List` require `admin` or `VIEW` on Store.

| Operation | Method | Path | Body / Query |
| --- | --- | --- | --- |
| Create Store | `POST` | `/api/v1/organizations/{organization}/stores` | `Store` JSON (`name` + one config block: `kafka`, `kinesis`, `postgresql`, `s3`, `icebergGlue`, `icebergRest`, `icebergUnity`, `databricks`, `snowflake`, `clickhouse`, `mongodb`, `oracle`, `salesforce`) |
| Get Store | `GET` | `/api/v1/organizations/{organization}/stores/{store}` | — |
| List Stores | `GET` | `/api/v1/organizations/{organization}/stores` | `?kind=<kind>&page_size=&page_token=` |
| Update Store | `PATCH` | `/api/v1/organizations/{organization}/stores/{store}` | `Store` JSON + `?update_mask=<paths>` (requires `If-Match` or body `etag`) |
| Delete Store | `DELETE` | `/api/v1/organizations/{organization}/stores/{store}` | — |

Credential fields inside a `Store` config are `SecretRef` objects (`{"secret":"<credential>","key":"<key>"}`), never inline plaintext secrets.

## Schema Registries (`SchemaRegistryService`)

| Operation | Method | Path | Body / Query |
| --- | --- | --- | --- |
| Create Schema Registry | `POST` | `/api/v1/organizations/{organization}/schemaregistries` | `SchemaRegistry` JSON |
| Get Schema Registry | `GET` | `/api/v1/organizations/{organization}/schemaregistries/{name}` | — |
| List Schema Registries | `GET` | `/api/v1/organizations/{organization}/schemaregistries` | `?page_size=&page_token=` |
| Update Schema Registry | `PATCH` | `/api/v1/organizations/{organization}/schemaregistries/{name}` | `SchemaRegistry` JSON + `?update_mask=<paths>` (requires `If-Match` or body `etag`) |
| Delete Schema Registry | `DELETE` | `/api/v1/organizations/{organization}/schemaregistries/{name}` | — |

## Catalog: Databases & Schemas (`DatabaseService`, `SchemaService`)

| Operation | Method | Path |
| --- | --- | --- |
| List Databases | `GET` | `/api/v1/organizations/{organization}/databases` |
| Get Database | `GET` | `/api/v1/organizations/{organization}/databases/{db}` |
| List Schemas | `GET` | `/api/v1/organizations/{organization}/databases/{db}/schemas` |
| Get Schema | `GET` | `/api/v1/organizations/{organization}/databases/{db}/schemas/{schema}` |

## Entities (`EntityService`)

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| List Entities | `GET` | `/api/v1/organizations/{organization}/stores/{store}/entities` | — |
| Describe Entity | `GET` | `/api/v1/organizations/{organization}/stores/{store}/entities/{path}` | — |
| Sample Records | `POST` | `/api/v1/organizations/{organization}/stores/{store}/entities:print` | `PrintEntityRequest` JSON |

## Relations (`RelationService`)

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| Create Relation | `POST` | `/api/v1/organizations/{organization}/relations` | `Relation` JSON |
| Get Relation | `GET` | `/api/v1/organizations/{organization}/relations/{relation}` | — |
| List Relations | `GET` | `/api/v1/organizations/{organization}/relations` | — |
| Delete Relation | `DELETE` | `/api/v1/organizations/{organization}/relations/{relation}` | — |

## Functions & Function Sources (`FunctionSourceService`, `FunctionService`)

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| Create Function Source | `POST` | `/api/v1/organizations/{organization}/functionsources` | `FunctionSource` JSON |
| Get Function Source | `GET` | `/api/v1/organizations/{organization}/functionsources/{name}` | — |
| List Function Sources | `GET` | `/api/v1/organizations/{organization}/functionsources` | — |
| Delete Function Source | `DELETE` | `/api/v1/organizations/{organization}/functionsources/{name}` | — |
| Create Function | `POST` | `/api/v1/organizations/{organization}/functions` | `Function` JSON |
| Get Function | `GET` | `/api/v1/organizations/{organization}/functions/{name}` | — |
| List Functions | `GET` | `/api/v1/organizations/{organization}/functions` | — |
| Delete Function | `DELETE` | `/api/v1/organizations/{organization}/functions/{name}` | — |

## Queries & Query History (`QueryService`, `QueryHistoryService`)

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| Create Query | `POST` | `/api/v1/organizations/{organization}/queries` | `CreateQueryRequest` JSON |
| Get Query | `GET` | `/api/v1/organizations/{organization}/queries/{query}` | — |
| List Queries | `GET` | `/api/v1/organizations/{organization}/queries` | — |
| Delete Query | `DELETE` | `/api/v1/organizations/{organization}/queries/{query}` | — |
| Get Query History | `GET` | `/api/v1/organizations/{organization}/queryhistories/{name}` | — |
| List Query Histories | `GET` | `/api/v1/organizations/{organization}/queryhistories` | — |

## Workload Secrets (`WorkloadSecretService`)

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| Create Workload Secret | `POST` | `/api/v1/organizations/{organization}/workload-secrets` | `WorkloadSecret` JSON |
| Get Workload Secret | `GET` | `/api/v1/organizations/{organization}/workload-secrets/{name}` | — |
| List Workload Secrets | `GET` | `/api/v1/organizations/{organization}/workload-secrets` | — |
| Delete Workload Secret | `DELETE` | `/api/v1/organizations/{organization}/workload-secrets/{name}` | — |

## Machine Clients (`MachineClientService`)

`admin`-only; requires IdP machine-client provisioning to be configured and licensed. A newly created client secret is returned once on `POST`.

| Operation | Method | Path | Body |
| --- | --- | --- | --- |
| Create Machine Client | `POST` | `/api/v1/organizations/{organization}/machine-clients` | `MachineClient` JSON |
| List Machine Clients | `GET` | `/api/v1/organizations/{organization}/machine-clients` | — |
| Delete Machine Client | `DELETE` | `/api/v1/organizations/{organization}/machine-clients/{name}` | — |

## Terraform Export (`ExportService`)

| Operation | Method | Path |
| --- | --- | --- |
| Export Organization Resources | `GET` | `/api/v1/organizations/{organization}/export` |
