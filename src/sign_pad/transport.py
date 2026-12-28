"""HTTP transport for the SignSecure SDK, built on :mod:`urllib.request`.

The :class:`Transport` is the single choke point every request flows through. It:

* joins ``base_url`` + path and appends query params;
* sets ``Authorization: Bearer <apiKey>`` (skippable for the unauthenticated
  health check), ``User-Agent``, ``Accept: application/json``, and — for JSON
  bodies — ``Content-Type: application/json``;
* JSON-encodes request bodies and JSON-decodes responses;
* enforces the per-request ``timeout``;
* retries GET on HTTP 429 / 5xx / network / timeout errors
  with exponential backoff + full jitter, honoring ``Retry-After``, capped
  at ``max_retries``;
* parses the ``{ code, message, details, requestId, timestamp }`` error envelope
  into the typed exception hierarchy.

It also implements the presigned S3 multipart upload used by ``createAndUpload``.
Only the standard library is used — no third-party dependencies.
"""

from __future__ import annotations

import copy
import email.utils
import io
import json
import random
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Dict, List, Mapping, Optional, Tuple, Union

from . import errors
from .config import ClientConfig, ConfigurationError

__all__ = ["Transport", "QueryParams", "JsonBody"]

#: Acceptable query-param values (``None`` and empty lists are dropped).
QueryValue = Union[str, int, float, bool, None]
QueryParams = Mapping[str, QueryValue]

#: An already-serializable JSON request body (a model's ``to_dict`` output).
JsonBody = Mapping[str, Any]

_RETRY_BASE_DELAY = 0.5  # seconds
_RETRY_MAX_DELAY = 8.0  # ceiling per attempt, seconds
_JSON_CONTENT_TYPE = "application/json"
_MEDIA_TYPE_RE = re.compile(r"^[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


class Transport:
    """Performs HTTP requests against the SignSecure API with retries.

    Resource clients call :meth:`request_json` for API operations and
    :meth:`upload_file` for the presigned S3 upload. This class is safe to share
    across resource clients and is created once per :class:`SignSecureClient`.
    """

    def __init__(
        self,
        config: ClientConfig,
        *,
        opener: Optional[urllib.request.OpenerDirector] = None,
    ) -> None:
        """Initialize the transport.

        Args:
            config: The resolved client configuration.
            opener: An optional custom urllib opener, primarily for testing. When
                omitted, a default opener with no automatic redirect-to-GET
                surprises is built.
        """
        self._config = config
        if opener is None:
            self._opener = urllib.request.OpenerDirector()
            self._opener.add_handler(urllib.request.HTTPHandler())
            self._opener.add_handler(urllib.request.HTTPSHandler())
        else:
            self._opener = opener

    def with_config(self, config: ClientConfig) -> "Transport":
        """Return a transport with another configuration and the same opener."""
        transport = copy.copy(self)
        transport._config = config
        return transport

    # ----------------------------------------------------------------- #
    # Public API
    # ----------------------------------------------------------------- #
    def request_json(
        self,
        method: str,
        path: str,
        *,
        query: Optional[QueryParams] = None,
        body: Optional[JsonBody] = None,
        authenticated: bool = True,
    ) -> Optional[Any]:
        """Perform a JSON API request and return the decoded response body.

        Args:
            method: HTTP method, e.g. ``"GET"`` or ``"POST"``.
            path: Path relative to the base URL, e.g. ``"/envelopes"``.
            query: Optional query parameters; ``None`` values are omitted.
            body: Optional JSON body; when provided it is serialized and
                ``Content-Type: application/json`` is set. Pass ``{}`` to send an
                explicit empty object.
            authenticated: Whether to send the ``Authorization`` header. Set
                ``False`` only for the unauthenticated health check.

        Returns:
            The decoded JSON body (``dict``/``list``/scalar), or ``None`` for an
            empty (e.g. ``204``) response.

        Raises:
            sign_pad.errors.SignSecureError: On any API or transport failure,
                as the most specific subclass.
        """
        url = self._build_url(path, query)
        data: Optional[bytes] = None
        headers = self._base_headers(authenticated=authenticated)
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = _JSON_CONTENT_TYPE
        # The API keeps the answer to a POST only. Other methods are not affected.
        if method.upper() == "POST" and self._config.idempotency_key is not None:
            headers = {k: v for k, v in headers.items() if k.lower() != "idempotency-key"}
            headers["Idempotency-Key"] = self._config.idempotency_key

        _status, raw, _resp_headers = self._send_with_retries(
            method=method.upper(),
            url=url,
            data=data,
            headers=headers,
        )
        return self._decode_json(raw) if raw else None

    def request_text(
        self,
        method: str,
        path: str,
        *,
        query: Optional[QueryParams] = None,
        authenticated: bool = True,
    ) -> str:
        """Perform an API request and return the successful UTF-8 response body."""
        _status, raw, _headers = self._send_with_retries(
            method=method.upper(),
            url=self._build_url(path, query),
            data=None,
            headers=self._base_headers(authenticated=authenticated),
        )
        return raw.decode("utf-8")

    def upload_file(
        self,
        url: str,
        fields: Mapping[str, str],
        file_bytes: bytes,
        *,
        file_name: str = "file",
        content_type: str = "application/pdf",
    ) -> None:
        """Perform the presigned S3 multipart POST for an uploaded document.

        Appends every entry of ``fields`` first (in iteration order), then the
        file as a part named ``file`` last, and POSTs to ``url``. No
        ``Authorization`` header is sent (the request goes to S3, not the API).
        A 2xx (typically ``204``) is success.

        Args:
            url: The presigned S3 endpoint (``upload.url``).
            fields: The presigned form fields (``upload.fields``), sent first.
            file_bytes: The raw PDF bytes.
            file_name: The filename recorded in the file part.
            content_type: The file part's content type; PDFs only.

        Raises:
            sign_pad.errors.NetworkError: If S3 rejects the upload or the
                connection fails.
            sign_pad.errors.TimeoutError: If the upload exceeds ``timeout``.
        """
        _validate_http_url(url)
        boundary = f"----signsecure{uuid.uuid4().hex}"
        payload = self._encode_multipart(
            boundary, fields, file_bytes, file_name, content_type
        )
        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": self._config.user_agent,
        }
        request = urllib.request.Request(
            url, data=payload, headers=headers, method="POST"
        )
        try:
            with self._opener.open(request, timeout=self._config.timeout) as resp:
                status = resp.getcode()
        except urllib.error.HTTPError as exc:
            detail = _safe_read(exc)
            raise errors.NetworkError(
                f"File upload to storage failed with HTTP {exc.code}: {detail}",
                cause=exc,
            ) from exc
        except (TimeoutError, socket.timeout) as exc:
            raise errors.TimeoutError(
                f"File upload timed out after {self._config.timeout}s.", cause=exc
            ) from exc
        except urllib.error.URLError as exc:
            if _is_timeout(exc.reason):
                raise errors.TimeoutError(
                    f"File upload timed out after {self._config.timeout}s.", cause=exc
                ) from exc
            raise errors.NetworkError(
                f"File upload to storage failed: {exc.reason}", cause=exc
            ) from exc
        except OSError as exc:
            raise errors.NetworkError(
                f"File upload to storage failed: {exc}", cause=exc
            ) from exc

        if not 200 <= status < 300:
            raise errors.NetworkError(
                f"File upload to storage returned unexpected status {status}."
            )

    # ----------------------------------------------------------------- #
    # Request building
    # ----------------------------------------------------------------- #
    def _build_url(self, path: str, query: Optional[QueryParams]) -> str:
        """Join the base URL with ``path`` and encode non-null query params."""
        base = self._config.base_url
        joined = base + ("" if path.startswith("/") else "/") + path
        if not query:
            return joined
        pairs: List[Tuple[str, str]] = []
        for key, value in query.items():
            if value is None:
                continue
            if isinstance(value, bool):
                pairs.append((key, "true" if value else "false"))
            else:
                pairs.append((key, str(value)))
        if not pairs:
            return joined
        sep = "&" if "?" in joined else "?"
        return joined + sep + urllib.parse.urlencode(pairs)

    def _base_headers(self, *, authenticated: bool) -> Dict[str, str]:
        """Build the default header set, merging configured default headers."""
        headers: Dict[str, str] = {
            "Accept": _JSON_CONTENT_TYPE,
            "User-Agent": self._config.user_agent,
        }
        for key, value in self._config.default_headers.items():
            # default_headers cannot override Authorization (added below).
            if key.lower() in {"authorization", "x-api-key", "x-signsecure-workspace-id"}:
                continue
            headers[key] = value
        if authenticated:
            headers["Authorization"] = f"Bearer {self._config.api_key}"
            if self._config.workspace_id is not None:
                headers["X-SignSecure-Workspace-Id"] = self._config.workspace_id
        return headers

    # ----------------------------------------------------------------- #
    # Send + retry
    # ----------------------------------------------------------------- #
    def _send_with_retries(
        self,
        *,
        method: str,
        url: str,
        data: Optional[bytes],
        headers: Mapping[str, str],
    ) -> Tuple[int, bytes, Mapping[str, str]]:
        """Send one request, retrying retryable failures per the retry policy.

        Returns:
            A ``(status_code, body_bytes, response_headers)`` tuple on success.

        Raises:
            sign_pad.errors.SignSecureError: The last error after exhausting
                retries, or immediately for non-retryable errors.
        """
        attempt = 0
        max_attempts = self._config.max_retries + 1 if method == "GET" else 1
        last_error: errors.SignSecureError

        while True:
            attempt += 1
            try:
                status, raw, resp_headers = self._send_once(
                    method=method, url=url, data=data, headers=headers
                )
            except errors.SignSecureError as exc:
                # NetworkError / TimeoutError are retryable.
                last_error = exc
                retry_after = None
                is_retryable = getattr(exc, "retryable", False)
            else:
                if 200 <= status < 300:
                    return status, raw, resp_headers
                # Non-2xx: parse into a typed ApiError.
                retry_after = _parse_retry_after(resp_headers.get("retry-after"))
                api_error = self._error_from_http(status, raw, retry_after)
                last_error = api_error
                is_retryable = api_error.retryable

            if not is_retryable or attempt >= max_attempts:
                raise last_error

            delay = self._compute_backoff(attempt, retry_after)
            time.sleep(delay)

    def _send_once(
        self,
        *,
        method: str,
        url: str,
        data: Optional[bytes],
        headers: Mapping[str, str],
    ) -> Tuple[int, bytes, Mapping[str, str]]:
        """Perform exactly one HTTP attempt.

        Returns:
            A ``(status, body_bytes, headers)`` tuple. Non-2xx HTTP responses are
            returned (not raised) so the caller can parse the error envelope;
            transport-level failures raise :class:`NetworkError` /
            :class:`TimeoutError`.
        """
        _validate_http_url(url)
        request = urllib.request.Request(
            url, data=data, headers=dict(headers), method=method
        )
        try:
            with self._opener.open(request, timeout=self._config.timeout) as resp:
                body = resp.read()
                return resp.getcode(), body, _headers_to_map(resp.headers)
        except urllib.error.HTTPError as exc:
            # An HTTP error IS a response; return it for envelope parsing.
            body = _safe_read_bytes(exc)
            return exc.code, body, _headers_to_map(exc.headers)
        except (TimeoutError, socket.timeout) as exc:
            raise errors.TimeoutError(
                f"Request timed out after {self._config.timeout}s.", cause=exc
            ) from exc
        except urllib.error.URLError as exc:
            # Some timeouts surface as URLError wrapping a socket timeout.
            if _is_timeout(exc.reason):
                raise errors.TimeoutError(
                    f"Request timed out after {self._config.timeout}s.", cause=exc
                ) from exc
            raise errors.NetworkError(
                f"Network error contacting SignSecure: {exc.reason}", cause=exc
            ) from exc
        except OSError as exc:  # pragma: no cover - defensive
            raise errors.NetworkError(
                f"Network error contacting SignSecure: {exc}", cause=exc
            ) from exc

    def _compute_backoff(self, attempt: int, retry_after: Optional[float]) -> float:
        """Compute the delay before the next retry.

        Uses exponential backoff with full jitter (base 0.5s, factor 2, capped at
        8s). If ``retry_after`` is provided it takes precedence, and the SDK waits
        at least that long.
        """
        exp = _RETRY_BASE_DELAY * (2 ** (attempt - 1))
        exp = min(exp, _RETRY_MAX_DELAY)
        jittered = random.uniform(0, exp)
        if retry_after is not None:
            return max(retry_after, jittered)
        return jittered

    # ----------------------------------------------------------------- #
    # Decoding / error parsing
    # ----------------------------------------------------------------- #
    def _decode_json(self, raw: bytes) -> Any:
        """Decode a response body as JSON, raising on malformed payloads."""
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise errors.SignSecureError(
                f"Failed to decode JSON response: {exc}"
            ) from exc

    def _error_from_http(
        self, status: int, raw: bytes, retry_after: Optional[float]
    ) -> errors.ApiError:
        """Parse a non-2xx response body into the right :class:`ApiError`."""
        code: Optional[str] = None
        message = f"HTTP {status}"
        details: Optional[Any] = None
        request_id: Optional[str] = None
        timestamp: Optional[str] = None

        if raw:
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                parsed = None
            if isinstance(parsed, Mapping):
                code = _opt_str(parsed.get("code"))
                message = _opt_str(parsed.get("message")) or message
                details = parsed.get("details")
                request_id = _opt_str(parsed.get("requestId"))
                timestamp = _opt_str(parsed.get("timestamp"))

        return errors.error_from_response(
            status,
            code=code,
            message=message,
            details=details,
            request_id=request_id,
            timestamp=timestamp,
            retry_after=retry_after,
        )

    # ----------------------------------------------------------------- #
    # Multipart encoding
    # ----------------------------------------------------------------- #
    @staticmethod
    def _encode_multipart(
        boundary: str,
        fields: Mapping[str, str],
        file_bytes: bytes,
        file_name: str,
        content_type: str,
    ) -> bytes:
        """Encode a multipart/form-data body: fields first, ``file`` part last."""
        if not isinstance(content_type, str) or not _MEDIA_TYPE_RE.fullmatch(content_type):
            raise ValueError("content_type must be a valid media type")

        buffer = io.BytesIO()
        dash = f"--{boundary}\r\n".encode("utf-8")

        for key, value in fields.items():
            safe_key = _sanitize_multipart_parameter(key)
            buffer.write(dash)
            buffer.write(
                f'Content-Disposition: form-data; name="{safe_key}"\r\n\r\n'.encode("utf-8")
            )
            buffer.write(str(value).encode("utf-8"))
            buffer.write(b"\r\n")

        safe_file_name = _sanitize_multipart_parameter(_multipart_basename(file_name))
        buffer.write(dash)
        buffer.write(
            (
                f'Content-Disposition: form-data; name="file"; '
                f'filename="{safe_file_name}"\r\n'
                f"Content-Type: {content_type}\r\n\r\n"
            ).encode("utf-8")
        )
        buffer.write(file_bytes)
        buffer.write(b"\r\n")
        buffer.write(f"--{boundary}--\r\n".encode("utf-8"))
        return buffer.getvalue()

# --------------------------------------------------------------------------- #
# Module-level helpers
# --------------------------------------------------------------------------- #
def _headers_to_map(headers: Any) -> Dict[str, str]:
    """Normalize case-insensitive HTTP field names for plain dict lookups."""
    result: Dict[str, str] = {}
    if headers is None:
        return result
    try:
        items = headers.items()
    except AttributeError:  # pragma: no cover - defensive
        return result
    for key, value in items:
        result[str(key).lower()] = str(value)
    return result


def _validate_http_url(url: str) -> None:
    """Reject non-HTTP schemes before urllib can dispatch to another handler."""
    try:
        scheme = urllib.parse.urlsplit(url).scheme.lower()
    except ValueError as exc:
        raise ConfigurationError(f"Invalid request URL: {exc}") from exc
    if scheme not in {"http", "https"}:
        raise ConfigurationError("Request URL scheme must be http or https")


def _sanitize_multipart_parameter(value: str) -> str:
    """Remove header controls and quote multipart disposition parameters."""
    cleaned = _CONTROL_CHARS_RE.sub("", str(value))
    return cleaned.replace("\\", "\\\\").replace('"', '\\"')


def _multipart_basename(value: str) -> str:
    """Extract a basename while treating Windows and POSIX separators alike."""
    return str(value).replace("\\", "/").rsplit("/", 1)[-1]


def _parse_retry_after(value: Optional[str]) -> Optional[float]:
    """Parse a ``Retry-After`` header (delta-seconds or HTTP-date) to seconds."""
    if not value:
        return None
    value = value.strip()
    if value.isdigit():
        return float(value)
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if parsed is None:
        return None
    delta = parsed.timestamp() - time.time()
    return max(0.0, delta)


def _opt_str(value: Any) -> Optional[str]:
    """Return ``str(value)`` or ``None`` when ``value`` is ``None``."""
    return None if value is None else str(value)


def _safe_read(exc: urllib.error.HTTPError) -> str:
    """Read an HTTPError body as text, tolerating read failures."""
    return _safe_read_bytes(exc).decode("utf-8", errors="replace")


def _safe_read_bytes(exc: urllib.error.HTTPError) -> bytes:
    """Read an HTTPError body as bytes, tolerating read failures."""
    try:
        return exc.read()
    except Exception:  # pragma: no cover - defensive
        return b""


def _is_timeout(reason: Any) -> bool:
    """Heuristically detect a socket timeout wrapped inside a ``URLError``."""
    if isinstance(reason, (TimeoutError, socket.timeout)):
        return True
    return "timed out" in str(reason).lower()
