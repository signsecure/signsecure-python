"""Demonstrate the typed error hierarchy and error-envelope parsing.

The transport parses ``{ code, message, details, requestId, timestamp }`` into
the most specific exception by HTTP status. This example constructs a few errors
directly (no network needed) to show the mapping and the typed accessors, then
sketches how you would catch them around a real call.

Run:
    python examples/error_handling.py
"""

from __future__ import annotations

from signsecure import (
    ApiError,
    AuthenticationError,
    NetworkError,
    NotFoundError,
    RateLimitError,
    SignSecureError,
    TimeoutError,
    ValidationError,
)
from signsecure.errors import error_from_response


def show_mapping() -> None:
    """Show how HTTP status + code map to exception classes."""
    samples = [
        error_from_response(401, code="UNAUTHORIZED", message="Invalid or missing API key"),
        error_from_response(404, code="NOT_FOUND", message="Envelope not found"),
        error_from_response(
            403, code="FORBIDDEN", message="API key usage limit exceeded"
        ),
        error_from_response(
            429, code="TOO_MANY_REQUESTS", message="API key rate limit exceeded", retry_after=30.0
        ),
        error_from_response(
            400,
            code="VALIDATION_ERROR",
            message="fileName: Required",
            details={
                "validation": {
                    "fieldErrors": {"fileName": ["Required"]},
                    "formErrors": [],
                }
            },
        ),
    ]
    for err in samples:
        print(f"{err.status_code} {err.code!r:20} -> {type(err).__name__}")
        if isinstance(err, ValidationError):
            print("   field errors:", err.field_errors())
        if isinstance(err, RateLimitError) and err.retryable:
            print("   retry_after:", err.retry_after)


def realistic_try_except() -> None:
    """Sketch of catching each error class around a real API call."""
    from signsecure import SignSecureClient

    client = SignSecureClient(api_key="signsecure_demo")
    try:
        # A real call would go here, e.g. client.envelopes.get("missing").
        raise NotFoundError(
            "Envelope not found", status_code=404, code="NOT_FOUND", request_id="req_1"
        )
    except AuthenticationError:
        print("Check your API key.")
    except NotFoundError as e:
        print(f"Not found (request {e.request_id}).")
    except ValidationError as e:
        print("Invalid request:", e.field_errors())
    except RateLimitError as e:
        if e.status_code == 403:
            print("API key quota exhausted. Check the key's usage limit.")
        elif e.retry_after is not None:
            print(f"Rate limited. Wait {e.retry_after}s.")
        else:
            print("Rate limited. Back off before trying again.")
    except ApiError as e:
        print("API error:", e.status_code, e.code)
    except (NetworkError, TimeoutError) as e:
        print("Transport problem:", e)
    except SignSecureError as e:
        print("Unexpected SDK error:", e)


if __name__ == "__main__":
    show_mapping()
    print("-" * 40)
    realistic_try_except()
