"""Typed exception hierarchy for the SignSecure SDK.

Every failure the SDK can raise is a subclass of :class:`SignSecureError`. HTTP
error responses are parsed from the standard error envelope
``{ code, message, details?, requestId, timestamp }`` into an :class:`ApiError`
subclass chosen by HTTP status (and, for a few buckets, by ``code`` /
``message``). Transport-level failures surface as :class:`NetworkError` or
:class:`TimeoutError`.

The mapping is defined by the SDK design contract (SPEC.md §5):

* 400 / 422 → :class:`ValidationError`
* 401 → :class:`AuthenticationError`
* 403 with message ``API key usage limit exceeded`` → :class:`RateLimitError`
* 403 (other) → :class:`PermissionError`
* 404 → :class:`NotFoundError`
* 409 → :class:`ConflictError`
* 429 → :class:`RateLimitError`
* 5xx → :class:`ServerError`
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

__all__ = [
    "SignSecureError",
    "ApiError",
    "AuthenticationError",
    "PermissionError",
    "NotFoundError",
    "ValidationError",
    "ConflictError",
    "RateLimitError",
    "ServerError",
    "NetworkError",
    "TimeoutError",
    "error_from_response",
]


class SignSecureError(Exception):
    """Base class for every error raised by the SignSecure SDK.

    Catch this to handle any SDK failure — API errors, network failures, and
    timeouts alike.
    """


class ApiError(SignSecureError):
    """Raised for any non-2xx HTTP response from the SignSecure API.

    Carries the parsed error envelope. The concrete subclass raised is chosen
    by HTTP status (see the module docstring); catch :class:`ApiError` to handle
    all HTTP errors uniformly, or a subclass for a specific status.

    Attributes:
        status_code: The HTTP status code of the response.
        code: The machine-readable error constant, e.g. ``"VALIDATION_ERROR"``.
        message: The human-readable error message.
        details: The raw ``details`` object, whose shape varies by ``code``
            (see SPEC.md §5.3). ``None`` when the envelope omitted it.
        request_id: The server-assigned request id (e.g. ``"req_abc123"``),
            useful when contacting support. ``None`` if absent.
        timestamp: The ISO-8601 timestamp of the error. ``None`` if absent.
    """

    #: Whether this error class is safe to retry under the SDK retry policy.
    retryable: bool = False

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        code: Optional[str] = None,
        details: Optional[Any] = None,
        request_id: Optional[str] = None,
        timestamp: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        self.request_id = request_id
        self.timestamp = timestamp

    def __str__(self) -> str:
        parts: List[str] = []
        if self.code:
            parts.append(self.code)
        parts.append(self.message)
        suffix = f" ({', '.join(filter(None, [f'status={self.status_code}', f'request_id={self.request_id}' if self.request_id else None])) })"
        return f"[{' '.join(parts)}]{suffix}" if parts else self.message + suffix

    def field_errors(self) -> Dict[str, List[str]]:
        """Return per-field validation messages for ``VALIDATION_ERROR``.

        Convenience accessor over ``details.validation.fieldErrors``. Returns an
        empty mapping when this error is not a validation error or carries no
        field errors.

        Returns:
            A mapping of field name to a list of error messages.
        """
        details = self.details
        if not isinstance(details, Mapping):
            return {}
        validation = details.get("validation")
        if not isinstance(validation, Mapping):
            return {}
        field_errors = validation.get("fieldErrors")
        if not isinstance(field_errors, Mapping):
            return {}
        result: Dict[str, List[str]] = {}
        for key, value in field_errors.items():
            if isinstance(value, list):
                result[str(key)] = [str(v) for v in value]
        return result


class AuthenticationError(ApiError):
    """Raised on HTTP 401 — the API key is missing, invalid, or revoked."""


class PermissionError(ApiError):  # noqa: A001 - deliberate SDK-facing name
    """Raised on HTTP 403 — key disabled/expired or insufficient permissions.

    The 403 "usage limit exceeded" case is raised as :class:`RateLimitError`
    instead, to distinguish exhausted API-key quotas.
    """


class NotFoundError(ApiError):
    """Raised on HTTP 404 — the requested resource does not exist."""


class ValidationError(ApiError):
    """Raised on HTTP 400 or 422 — the request was malformed or invalid.

    Use :meth:`ApiError.field_errors` to inspect per-field messages when
    ``code`` is ``"VALIDATION_ERROR"``.
    """


class ConflictError(ApiError):
    """Raised on HTTP 409 — a duplicate or constraint violation."""


class RateLimitError(ApiError):
    """Raised on HTTP 429 (or the 403 usage-limit case) — too many requests.

    Only GET requests returning 429 are retried. When the server provided a ``Retry-After`` header,
    :attr:`retry_after` holds the suggested wait in seconds.

    Attributes:
        retry_after: Seconds to wait before retrying, parsed from the
            ``Retry-After`` header, or ``None`` if the header was absent.
    """

    retryable = True

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        code: Optional[str] = None,
        details: Optional[Any] = None,
        request_id: Optional[str] = None,
        timestamp: Optional[str] = None,
        retry_after: Optional[float] = None,
    ) -> None:
        super().__init__(
            message,
            status_code=status_code,
            code=code,
            details=details,
            request_id=request_id,
            timestamp=timestamp,
        )
        self.retryable = status_code == 429
        self.retry_after = retry_after


class ServerError(ApiError):
    """Raised on HTTP 5xx — an internal server error. Retryable on GET requests."""

    retryable = True


class NetworkError(SignSecureError):
    """Raised when a request fails at the transport layer with no HTTP response.

    Covers connection failures, DNS resolution errors, and connection resets.
    Retryable on GET requests.

    Attributes:
        cause: The underlying exception, if any.
    """

    retryable = True

    def __init__(self, message: str, *, cause: Optional[BaseException] = None) -> None:
        super().__init__(message)
        self.cause = cause


class TimeoutError(SignSecureError):  # noqa: A001 - deliberate SDK-facing name
    """Raised when a single HTTP attempt exceeds the configured ``timeout``.

    Retryable on GET requests.

    Attributes:
        cause: The underlying exception, if any.
    """

    retryable = True

    def __init__(self, message: str, *, cause: Optional[BaseException] = None) -> None:
        super().__init__(message)
        self.cause = cause


def _looks_like_usage_limit(message: Optional[str]) -> bool:
    """Return whether a 403 message indicates the API-key usage limit."""
    if not message:
        return False
    return "usage limit exceeded" in message.lower()


def error_from_response(
    status_code: int,
    *,
    code: Optional[str],
    message: str,
    details: Optional[Any] = None,
    request_id: Optional[str] = None,
    timestamp: Optional[str] = None,
    retry_after: Optional[float] = None,
) -> ApiError:
    """Build the most specific :class:`ApiError` subclass for a response.

    The mapping is status-driven, refined by ``code``/``message`` for the 400
    and 403 buckets, exactly as specified in SPEC.md §5.2. Unknown 4xx statuses
    map to the :class:`ApiError` base (non-retryable); unknown statuses >= 500
    map to :class:`ServerError`.

    Args:
        status_code: The HTTP status code of the response.
        code: The ``code`` field from the error envelope, if present.
        message: The ``message`` field from the error envelope.
        details: The raw ``details`` object, if present.
        request_id: The ``requestId`` field, if present.
        timestamp: The ``timestamp`` field, if present.
        retry_after: Parsed ``Retry-After`` value in seconds, if present.

    Returns:
        An :class:`ApiError` (or subclass) instance ready to raise.
    """
    common: Dict[str, Any] = {
        "status_code": status_code,
        "code": code,
        "details": details,
        "request_id": request_id,
        "timestamp": timestamp,
    }

    if status_code == 429:
        return RateLimitError(message, retry_after=retry_after, **common)

    if status_code == 401:
        return AuthenticationError(message, **common)

    if status_code == 403:
        if _looks_like_usage_limit(message):
            return RateLimitError(message, retry_after=retry_after, **common)
        return PermissionError(message, **common)

    if status_code == 404:
        return NotFoundError(message, **common)

    if status_code == 409:
        return ConflictError(message, **common)

    if status_code in (400, 422):
        return ValidationError(message, **common)

    if status_code >= 500:
        return ServerError(message, **common)

    # Unknown 4xx (or other non-2xx) -> base ApiError, non-retryable.
    return ApiError(message, **common)
