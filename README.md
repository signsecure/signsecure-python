# Sign-Pad Python SDK by SignSecure

This server-side client targets [REST API v1](https://docs.signpad.signsecure.in/docs/api-reference).
The default base URL is `https://api.signpad.signsecure.in/api/v1`.
Set `SIGNSECURE_API_KEY` in the server environment. Use a key issued for the same
[environment](https://docs.signpad.signsecure.in/docs/api-reference#environments) as the API.

## Install

In a Python 3.9+ virtual environment, install the SDK from [PyPI](https://pypi.org/project/sign-pad/1.2.0/).

```bash
python -m pip install sign-pad==1.2.0
```

Upgrading from `signsecure`? Import `SignSecureClient` from `sign_pad`. The new distribution uses its own module so both SDKs can be installed without overwriting each other.

### Install from source

Extract the ZIP and keep the directory name shown in the install command.

[Download Python SDK](https://docs.signpad.signsecure.in/sdks/signsecure-python.zip)

Use Python 3.9 or later in a virtual environment.

```bash
python -m pip install ./signsecure-python
```

## Check your balance

```python
from sign_pad import SignSecureClient

client = SignSecureClient()
credits = client.credits.get_balance()
print(credits.context, credits.balance)
```

Use `SignSecureClient(workspace_id="slug:acme")` for a workspace with an All resources key.

An All resources key defaults to personal data. Omit the selector for keys
bound to a single scope. Check `context` for `personal`, `organization` or
`workspace_member` before making changes.

## Send a document

Follow the [full signing example](https://github.com/signsecure/signsecure-python/blob/v1.2.0/examples/full_signing_workflow.py) with a test PDF. Set `SIGNER_EMAIL` to an address you control before running it.
Sending can use credits and notify recipients. The upload helper creates a draft,
then posts the signed form and PDF to storage. Send the draft only after the upload succeeds.

[Reusable workflows](https://docs.signpad.signsecure.in/docs/api-reference/reusable-workflows) let you publish a definition and
launch a document from it. Check the run's `dispatch` result to see whether
invitations went out. See the [SDK guide](https://docs.signpad.signsecure.in/docs/api-reference/sdks#coverage-and-retries)
for operations available through REST.

## Per-resource usage

```python
# Health
client.health.check()                     # unauthenticated
client.health.info()                      # authenticated

# Envelopes
client.envelopes.create(body)
client.envelopes.list(status=EnvelopeStatus.PENDING, search="acme")
client.envelopes.get(envelope_id)
client.envelopes.update(envelope_id, UpdateEnvelopeRequest(title="New title"))
client.envelopes.delete(envelope_id)
client.envelopes.generate_upload_url(envelope_id)   # re-mint an expired upload URL
client.envelopes.get_download_url(envelope_id)
client.envelopes.send(envelope_id)
client.envelopes.get_status(envelope_id)
client.envelopes.cancel(envelope_id)

# Recipients
client.recipients.add(envelope_id, AddRecipientsRequest(recipients=[...]))
client.recipients.list(envelope_id)
client.recipients.remove(envelope_id, recipient_id)
client.recipients.send_reminder(envelope_id, recipient_id)

# Form fields
client.form_fields.save(envelope_id, SaveFieldsRequest(fields=[...]))
client.form_fields.list(envelope_id)
client.form_fields.get_values(envelope_id)
client.form_fields.delete(envelope_id, field_id)
client.form_fields.delete_all(envelope_id)

# Templates
client.templates.create(template_body)
client.templates.create_and_upload(file="nda.pdf", body=template_body)
client.templates.list(status="active", sort_by="usageCount")
client.templates.get(template_id)
client.templates.update(template_id, UpdateTemplateRequest(name="Renamed"))
client.templates.create_envelope(
    template_id,
    CreateEnvelopeFromTemplateRequest(
        title="NDA — Acme",
        recipient_mapping=[
            RecipientMappingEntry(
                template_recipient_id="tmpl_rcpt_1",
                name="Sam Doe",
                email="sam@example.com",
            )
        ],
    ),
)
client.templates.duplicate(template_id, DuplicateTemplateRequest(new_name="NDA copy"))
client.templates.delete(template_id)

# Reusable workflows
definitions = client.workflows.list()

# Credits
client.credits.get_balance()
client.credits.list_transactions(type="consume")
client.credits.get_usage(start_date="2026-01-01", end_date="2026-01-31")
```

## Error handling

Retry guidance below applies only to GET requests. A 403 usage limit requires a quota or key change.

Every failure is a subclass of `SignSecureError`. HTTP errors are parsed from the
`{ code, message, details?, requestId, timestamp }` envelope into the most
specific exception by status.

```python
from sign_pad import (
    SignSecureError, ApiError,
    AuthenticationError, PermissionError, NotFoundError, ValidationError,
    ConflictError, RateLimitError, ServerError, NetworkError, TimeoutError,
)

try:
    client.envelopes.get("env_does_not_exist")
except NotFoundError as e:
    print(e.status_code, e.code, e.message, e.request_id)
except ValidationError as e:
    # Convenience accessor for VALIDATION_ERROR details.
    for field, messages in e.field_errors().items():
        print(field, messages)
except RateLimitError as e:
    if e.status_code == 403:
        print("API key quota exhausted. Check the key's usage limit.")
    elif e.retry_after is not None:
        print(f"Rate limited. Wait {e.retry_after}s.")
    else:
        print("Rate limited. Back off before trying again.")
except ApiError as e:
    # Any other non-2xx response.
    print(e.status_code, e.code, e.message)
except (NetworkError, TimeoutError) as e:
    print("transport failure:", e)
except SignSecureError as e:
    print("catch-all:", e)
```

| HTTP | Exception             | GET retries? |
| ---- | --------------------- | -------- |
| 400 / 422 | `ValidationError`     | no       |
| 401       | `AuthenticationError` | no       |
| 403 (usage limit) | `RateLimitError` | no       |
| 403 (other)       | `PermissionError` | no       |
| 404       | `NotFoundError`       | no       |
| 409       | `ConflictError`       | no       |
| 429       | `RateLimitError`      | **yes**  |
| 5xx       | `ServerError`         | **yes**  |
| —         | `NetworkError`        | **yes**  |
| —         | `TimeoutError`        | **yes**  |

## Pagination

List endpoints return a `Page` — the current page's `items` plus `page_info`
metadata. Use `auto_paging_iter()` to walk every page transparently:

```python
page = client.envelopes.list(limit=50)

# This page only
for env in page.items:
    print(env.id, env.status)

print(page.page_info.total, page.page_info.has_next)

# Every envelope across all pages (fetched lazily)
for env in client.envelopes.list().auto_paging_iter():
    print(env.id)
```

`page`, `limit`, and any filters (`status`, `search`, `type`, `sort_by`,
`sort_order`) are preserved as the iterator advances.

## Retries and timeouts

Each attempt has a 30-second timeout by default. The client retries GET requests
up to twice on transient failures such as HTTP 429, 5xx, timeouts or connection
errors. A 403 usage limit stops immediately. Writes and PDF uploads are
attempted once. Keep the API error's `requestId` for support.

### Repeat a request safely

A send that times out may still have worked. Give the action a key, and make the
same call with the same key to repeat it:

```python
client.with_idempotency_key("order-1042-send").envelopes.send(envelope_id)
```

For 24 hours a repeated `POST` returns the first answer and does nothing new.
Use one key for one action. Without a key, check for an existing document before
you try again. See [the error codes](https://docs.signpad.signsecure.in/docs/api-reference#repeat-requests-safely)
for a key that is still in use or was used for another request.

## Versioning

- This SDK follows [Semantic Versioning](https://semver.org). The current
  version is **1.2.0**, exposed as both `sign_pad.VERSION` and
  `sign_pad.__version__`, and as `client.version`.
- Every request advertises `User-Agent: signsecure-python/1.2.0`.
- The SDK targets **API v1**. The base URL already includes the `/api/v1`
  prefix.
- **Forward compatibility:** unknown enum values returned by newer API versions
  are preserved as raw strings rather than raising, so your integration keeps
  working when the server adds new statuses or types.
- Breaking changes to the SDK's public surface will only ship in a new **major**
  version. See [CHANGELOG.md](https://github.com/signsecure/signsecure-python/blob/v1.2.0/CHANGELOG.md).

## License

[MIT](https://github.com/signsecure/signsecure-python/blob/v1.2.0/LICENSE) © SignSecure
