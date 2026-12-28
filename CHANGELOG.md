# Changelog

All notable changes to the SignSecure Python SDK are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-12-28

### Added

- Repeat a create, send or launch safely with `client.with_idempotency_key(key)`. It sends the `Idempotency-Key` header with `POST` requests.
- Let a signer choose from a list of methods with `signature_methods` on a recipient.
- Ask for an Aadhaar biometric signature with `SignatureMethod.AADHAAR_BIOMETRIC`.

## [1.1.0] - 2026-12-22

### Added

- Install the Sign-Pad Python SDK by SignSecure as `sign-pad`.
- Import `SignSecureClient` from `sign_pad`. The new distribution uses its own module so both SDKs can be installed without overwriting each other.

## [1.0.0] - 2026-12-22

Initial public release of the official SignSecure Python SDK.

### Added

- Select a workspace for an All resources key and check the active credit context.
- Create, publish and run reusable workflows. Inspect the run’s dispatch status before retrying.

- **`SignSecureClient`** — configurable client with `api_key` (falling back to
  the `SIGNSECURE_API_KEY` environment variable), `base_url` (defaults to
  `https://api.signpad.signsecure.in/api/v1`), `timeout` (30s), and `max_retries` (2).
- **Public `VERSION` constant** (`1.0.0`) and a fixed
  `User-Agent: signsecure-python/1.0.0` sent on every request alongside
  `Accept: application/json`.
- **Standard-library HTTP transport** (`urllib.request`, zero third-party
  runtime dependencies) with JSON encode/decode, per-request timeout, and
  Bearer authentication.
- **Automatic GET retries** with exponential backoff and full jitter on HTTP 429,
  5xx, network, and timeout errors,
  honoring the `Retry-After` header and capped at `max_retries`.
- **Typed error hierarchy**: `SignSecureError` base; `ApiError` with
  `status_code`, `code`, `message`, `details`, `request_id`, and `timestamp`;
  and the `AuthenticationError`, `PermissionError`, `NotFoundError`,
  `ValidationError`, `ConflictError`, `RateLimitError` (exposes `retry_after`),
  `ServerError`, `NetworkError`, and `TimeoutError` subclasses.
- **Fully typed models** (`@dataclass` with `from_dict`/`to_dict`) for every API
  schema, and **str-valued enums** for every enumerated field, with a
  forward-compatible unknown-value policy.
- **Resource clients** with typed methods including
  - `client.health` — `check`, `info`.
  - `client.envelopes` — `create`, `list`, `get`, `update`, `delete`,
    `generate_upload_url`, `get_download_url`, `send`, `get_status`, `cancel`.
  - `client.recipients` — `add`, `list`, `remove`, `send_reminder`.
  - `client.form_fields` — `save`, `list`, `delete_all`, `delete`, `get_values`.
  - `client.templates` — `create`, `list`, `get`, `update`, `delete`,
    `create_envelope`, `duplicate`.
  - `client.credits` — `get_balance`, `list_transactions`, `get_usage`.
- **`create_and_upload` convenience helpers** on `envelopes` and `templates`
  that create the resource and perform the presigned S3 multipart upload
  (fields first, `file` part last) in a single call, accepting a path, `bytes`,
  or a binary stream.
- **`Page` pagination wrapper** with an `auto_paging_iter()` generator that
  transparently walks all pages, returned by every paginated list
  (`envelopes.list`, `templates.list`, `recipients.list`,
  `credits.list_transactions`). The two form-field reads return the flat
  `FormFieldList` / `FilledValueList` (`items` + `total`) instead.
- **Presigned S3 multipart upload** support in the transport (fields first,
  `file` part last) powering the `create_and_upload` helpers.
- **`py.typed` marker** for PEP 561 inline type information.

[1.2.0]: https://github.com/signsecure/signsecure-python/releases/tag/v1.2.0
[1.1.0]: https://github.com/signsecure/signsecure-python/releases/tag/v1.1.0
[1.0.0]: https://github.com/signsecure/signsecure-python/releases/tag/v1.0.0
