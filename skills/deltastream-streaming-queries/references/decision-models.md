# Classify records with decision models

Built-in functions `ds_decision_classify` and `ds_decision_state` classify each record of a stream with an external decision model (a label, per-label probabilities, and a confidence). No `CREATE FUNCTION` or `CAST` is needed: both resolve as built-ins and return named fields.

## Functions

```sql
ds_decision_classify(message VARCHAR, key VARCHAR, spec VARCHAR)
  RETURNS STRUCT<
    choice VARCHAR,
    probabilities MAP<VARCHAR, DOUBLE>,
    confidence DOUBLE,
    score DOUBLE,
    question VARCHAR,
    spec VARCHAR,
    model VARCHAR,
    latency_ms BIGINT,
    cost_usd DOUBLE,
    error VARCHAR
  >

ds_decision_state(message VARCHAR, key VARCHAR, spec VARCHAR) RETURNS VARCHAR
```

- **`message`**: JSON record (default), free text (with `"input": "text"`), or an encrypted envelope string (with `"decrypt"`).
- **`key`**: record identifier, usually `record_key()` or an ID column. Never sent to the provider; used for logs and required to decrypt encrypted records. `NULL` is valid for clear records.
- **`spec`**: inline JSON starting with `{`, or the name of a Ready WorkloadSecret holding the JSON spec.

Result fields:

| Field | Meaning |
|---|---|
| `choice` | Label the model chose (`NULL` on error or `SKIPPED`). |
| `probabilities` | Label probabilities from the decision provider. |
| `confidence` | Provider-reported confidence in `[0, 1]`. |
| `score` | Probability of `question.alarm` (defaults to the first label in `question.criteria`); `NULL` on error or `SKIPPED`. |
| `question` | `question.name`, or `q` when omitted. |
| `spec` | `name@version#hash/source`; the hash changes on any spec edit. |
| `model` | Exact model version that answered. |
| `latency_ms`, `cost_usd` | Latency and provider-reported cost (cached hits return `0` cost). |
| `error` | `NULL` on success, otherwise an error code (the query never fails on row errors). |

Guard filters against error and skipped rows: `COALESCE(verdict->choice, 'UNKNOWN')`. Quote field names that collide with SQL keywords when needed (`verdict->"confidence"`, `verdict->"error"`). Persist classifications into a sink Relation once and build downstream filters or views on that sink so each record is classified once.

## Preview before going live

`ds_decision_state` takes the same arguments as `ds_decision_classify` and returns a header line (`# spec=<name@version#hash/source> diagnostics={...}`) followed by a newline and the exact text that would be sent, without calling any provider or needing an API key.

- Only text after the first newline is sent to the model.
- Check `missing_pointers`, `truncated`, `original_chars`, and `sent_chars` in `diagnostics`.
- When nothing would be sent, it returns `ERROR <CODE>` (for example `ERROR SKIPPED` or `ERROR STATE_EMPTY`).
- Use the same stored WorkloadSecret in both `ds_decision_state` and `ds_decision_classify` when reviewing side by side, and verify the `spec` hash matches.

Done when `ds_decision_state` on real records shows only the intended fields and masks with no unexpected `missing_pointers`.

## Secrets and egress

Store provider API keys, stored specs, and decryption private keysets as **WorkloadSecrets** ([workload-secrets](workload-secrets.md)): create each Credential via `machina credential create`, the Resource API, or MCP `create_credential`, and declare it with `'secret_ref'='<credential>/<key>'`.

Attach every WorkloadSecret the query uses in `QUERY WITH`:

```sql
QUERY WITH ('query.name' = '<name>', 'udf.secrets.name' = 'spec-secret,api-key-secret')
```

Egress: the planner adds port `443` for the default provider hosts (`openrouter.ai`, `api.typesafe.ai`, `generativelanguage.googleapis.com`, `api.openai.com`) whenever a query calls `ds_decision_classify`, merged with any hosts in `QUERY WITH ('egress.allow.uris' = '<host>:443')`. Add `egress.allow.uris` for Codiv (`api.codiv.ai:443`) or self-hosted endpoints. `ds_decision_state` makes no network calls and needs no egress.

## Spec

Unknown keys, wrong types, duplicate keys, and trailing JSON are rejected (`BAD_SPEC`).

| Field | Default | Meaning |
|---|---|---|
| `question.instructions` | required | What to decide. |
| `question.criteria` | required | At least two labels, each with a one-line description. |
| `question.alarm` | first label | Label whose probability becomes `score`. |
| `input` | `"json"` | `"json"` for JSON records; `"text"` for free text (JSON mode never falls back to raw text). |
| `state.fields` | required for JSON | Ordered `{"label": "...", "ptr": "/path"}` (or array of pointers with optional `"sep"`). Only listed fields leave DeltaStream. `{"label": "Record", "ptr": [""]}` sends the whole record as compact JSON. |
| `state.mask` | none | Applied before `state.fields` reads the record: replaces values under `ptr` with `*****` except keys in `keep_values` (matched at any depth). `"keep_values": "*"` preserves pre-masked values up to `max_value_len` (default `64`). Every mask must be read by a field. |
| `where` | none | Record predicates evaluated before any provider call; excluded records return `error = SKIPPED`. |
| `token_secret` | provider default | WorkloadSecret holding the provider API key. Name it explicitly. |
| `preset` | none | Connection defaults; explicit `api`, `endpoint`, `model` override independently. |
| `api`, `endpoint`, `model` | OpenRouter, Jev | Provider API format, URL, and model. Plain `http` is accepted only on private networks. |
| `zdr` | `true` | Zero data retention. Supported only through OpenRouter; every other provider requires `"zdr": false`. |
| `cache_ttl_s` | `3600` | Cache TTL in seconds for identical requests (`0` disables caching). |
| `timeout_ms` | `5000` (`120000` chat) | Per-attempt HTTP timeout in milliseconds. |
| `input_price_per_m_tokens` | none | USD per million input tokens for providers that report tokens rather than cost. |
| `name`, `version` | `inline`, `v1` | Labels in the result's `spec` field (`name` matches `[A-Za-z0-9][A-Za-z0-9._-]*`). |
| `decrypt` | none | HPKE decryption config: `{"keyset_secret": "<name>", "required": true}`. |
| `log.level`, `log.sample` | `summary`, `1` | `none` suppresses payload and summary logs; `state` logs payloads. |

Inline SQL specs: double apostrophes (`''`), omit semicolons, and break lines between JSON fields rather than inside values. Prefer a stored WorkloadSecret for production.

## Providers

| `preset` | `api` | Default `endpoint` | Default `model` | `zdr` | Egress |
|---|---|---|---|---|---|
| `openrouter` (default) | `openrouter-decisions` | `https://openrouter.ai/api/alpha/decisions` | `typesafe/jev-1.14` | `true` (set `false` for Gemini/OpenAI models on OpenRouter) | default |
| `typesafe` | `openrouter-decisions` | `https://api.typesafe.ai/v1/systemone` | `jev-latest` | `false` | default |
| `codiv` | `openrouter-decisions` | `https://api.codiv.ai/v1/systemone` | `openjev-latest` | `false` | `egress.allow.uris = 'api.codiv.ai:443'` |
| `gemini` | `gemini-decisions` | `https://generativelanguage.googleapis.com/v1beta/decisions` | `gemini-decision-1` | `false` | default |
| `openai` | `openai-decisions` | `https://api.openai.com/v1/decisions` | `gpt-6-luna` | `false` | default |
| `openrouter-chat` | chat (experimental LLM) | OpenRouter | `nvidia/nemotron-3.5-super-vl:free` | `true` | default |

## Encrypted records

Records encrypted by the producer before reaching Kafka use Tink hybrid public-key encryption (HPKE). The producer encrypts only the Kafka value with the public key, bound to the clear Kafka key (use a non-sensitive identifier such as an event ID); moving ciphertext to another key fails decryption (`DECRYPT_FAILED`). Producer-side encryption requires matching producer setup and key generation.

`ds_decision_classify` decrypts in memory inside the query, runs `where`, applies `state.mask`, and sends only the selected `state.fields` to the provider, returning the decision struct rather than the record. Select explicit fields and mask sensitive subtrees: plaintext disclosure to the provider depends on `state.fields` and `state.mask` (using `"ptr": [""]` sends the whole decrypted record during classification).

### 1. Store the private keyset and spec as WorkloadSecrets

Store the one-line Tink private keyset JSON, the spec JSON, and the provider API key in Credentials and declare a WorkloadSecret for each ([workload-secrets](workload-secrets.md)). Restrict access to the private keyset Credential and WorkloadSecret as you would to the plaintext data.

Example spec (stored as WorkloadSecret `audit-violation-spec`):

```json
{
  "name": "audit-violation",
  "token_secret": "openrouter-api-key",
  "decrypt": { "keyset_secret": "audit-keyset" },
  "where": [ { "ptr": "/read_only", "op": "equals", "value": false } ],
  "question": {
    "alarm": "VIOLATION",
    "instructions": "Judge whether this cloud API call is likely a security or policy violation. Request values are withheld.",
    "criteria": {
      "VIOLATION": "Likely weakens security: removes encryption, makes data public, broadens permissions, or disables logging.",
      "NO_VIOLATION": "Operational, cosmetic or cost-related, or tightens security."
    }
  },
  "state": {
    "fields": [
      { "label": "API call", "ptr": ["/source", "/event_name"], "sep": ":" },
      { "label": "Made by", "ptr": ["/identity/arn"] },
      { "label": "Request", "ptr": ["/request_shape"] }
    ],
    "mask": [ { "ptr": "/request_shape" } ]
  }
}
```

### 2. Read the encrypted topic

The encrypted Kafka value is a small JSON envelope holding the ciphertext. Declare the source Stream (`deltastream-relations`) so it reads the value whole as one string and keeps the Kafka key as `VARCHAR`:

```sql
CREATE STREAM "security"."public"."audit-trail" (message VARCHAR)
  WITH ('topic' = 'audit_trail_encrypted', 'value.format' = 'primitive',
        'key.format' = 'primitive', 'key.type' = 'VARCHAR', 'store' = 'kafka-store');
```

### 3. Classify into a sink Relation

Attach all three WorkloadSecrets (spec, provider API key, private keyset) and pass `record_key()` as the key argument:

```sql
INSERT INTO "security"."public"."audit-violations"
SELECT record_key() AS event_id,
       ds_decision_classify(message, record_key(), 'audit-violation-spec') AS verdict
FROM "security"."public"."audit-trail"
QUERY WITH (
  'query.name' = 'audit-violations',
  'udf.secrets.name' = 'audit-violation-spec,openrouter-api-key,audit-keyset'
);
```

### Encrypted-record behavior

- `where` runs on the decrypted record because SQL cannot inspect ciphertext; excluded rows return `error = SKIPPED` with no provider call.
- `ds_decision_state` returns the selected, masked decrypted fields: treat its output as readable data. A spec combining `decrypt` with whole-record selection (`"ptr": [""]`) cannot be previewed (`WHOLE_RECORD_PREVIEW_NOT_ALLOWED`).
- Clear records are refused (`NOT_ENCRYPTED`) by default. For a topic mixing clear and encrypted records, set `"decrypt": { "keyset_secret": "<name>", "required": false }`.

## Errors

| Code | Cause | Action |
|---|---|---|
| `SECRET_NOT_ATTACHED:<name>` | Secret missing from `udf.secrets.name`. | Add it to `QUERY WITH ('udf.secrets.name' = '...')`. |
| `NOT_ENCRYPTED` | Clear record when `decrypt.required` is `true` (default). | Encrypt at the producer, or set `"required": false` for mixed topics. |
| `DECRYPT_FAILED` | Ciphertext failed decryption (mismatched Kafka key or wrong private keyset). | Verify `record_key()` matches the encryption key and `keyset_secret` holds the matching private keyset. |
| `NO_KEY` | `key` argument is `NULL` or empty for an encrypted record. | Pass `record_key()` on a Relation declared with `'key.format' = 'primitive'`. |
| `BAD_KEYSET` | Private-key secret does not hold a valid Tink private keyset JSON. | Update the Credential value with the exported Tink private keyset JSON (`machina credential update`, Resource API `PUT`, or MCP `update_credential`). |
| `WHOLE_RECORD_PREVIEW_NOT_ALLOWED` | `ds_decision_state` called on a `decrypt` spec using `"ptr": [""]`. | Select explicit fields in `state.fields`. |
| `BAD_SPEC:<reason>` | Invalid spec JSON, unknown key, or bad field type. | Fix the spec per `<reason>`. |
| `STATE_INVALID_JSON` | Malformed JSON input (or non-object/array) in JSON mode. | Fix input or set `"input": "text"` for free text. |
| `STATE_EMPTY` | Every selected `state.fields` pointer was missing. | Check `missing_pointers` via `ds_decision_state`. |
| `INSECURE_ENDPOINT:<host>` | Plain `http` to a public host. | Use `https` or a private-network host. |
| `CONNECT_FAILED:<host>` | Egress blocked or host unreachable. | Add `<host>:443` to `QUERY WITH ('egress.allow.uris' = '...')`. |
| `HTTP_401`, `HTTP_403` | Provider rejected or missed the API key. | Verify `token_secret` and update its Credential value if needed. |
| `HTTP_429`, `HTTP_<status>:<reason>` | Rate limit, quota, or provider refusal (e.g. `HTTP_400:safety`). | Check provider quota, lower call rate, or act on `<reason>`. |
| `CIRCUIT_OPEN:<last error>` | 5 consecutive failures paused calls for 30 s. | Fix `<last error>`; calls resume automatically. |
| `TIMEOUT` | No response within `timeout_ms`. | Raise `timeout_ms` or check provider health. |
| `BAD_RESPONSE` | Provider response did not match the spec's labels. | Check `api` and `model`. |
| `REFUSED` | Model declined the question (OpenAI). | Review record and `question`. |
| `SKIPPED` | Record excluded by spec `where`; no provider call made. | Expected. |
