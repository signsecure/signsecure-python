"""Client configuration for the SignSecure SDK.

:class:`ClientConfig` holds the resolved, validated configuration used by the
client and transport. It resolves the API key (with an ``SIGNSECURE_API_KEY``
environment fallback), trims a trailing slash from the base URL, and applies the
default timeout, retry count, and ``User-Agent``.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Dict, Optional

from ._version import USER_AGENT

__all__ = [
    "ClientConfig",
    "DEFAULT_BASE_URL",
    "LOCAL_BASE_URL",
    "DEFAULT_TIMEOUT",
    "DEFAULT_MAX_RETRIES",
    "API_KEY_ENV_VAR",
]

#: The production base URL. Already includes the ``/api/v1`` prefix.
DEFAULT_BASE_URL: str = "https://api.signpad.signsecure.in/api/v1"

#: The local-development base URL, for convenience.
LOCAL_BASE_URL: str = "http://localhost:3000/api/v1"

#: Default per-request timeout in seconds.
DEFAULT_TIMEOUT: float = 30.0

#: Default maximum number of retries (up to 3 total attempts).
DEFAULT_MAX_RETRIES: int = 2

#: Environment variable consulted when ``api_key`` is not passed explicitly.
API_KEY_ENV_VAR: str = "SIGNSECURE_API_KEY"


class ConfigurationError(ValueError):
    """Raised at construction time when required configuration is missing."""


@dataclass
class ClientConfig:
    """Resolved, validated configuration for a :class:`~sign_pad.SignSecureClient`.

    Attributes:
        api_key: The resolved API key (``signsecure_...``).
        workspace_id: Optional selector applied to authenticated API requests.
        base_url: The base URL with any trailing slash trimmed.
        timeout: Per-request timeout in seconds.
        max_retries: Maximum number of retries per GET request.
        user_agent: The ``User-Agent`` header value.
        default_headers: Extra headers merged into every request. These cannot
            override ``Authorization``.
        idempotency_key: Sent with every POST. Set by
            :meth:`~sign_pad.SignSecureClient.with_idempotency_key`.
    """

    api_key: str
    base_url: str = DEFAULT_BASE_URL
    timeout: float = DEFAULT_TIMEOUT
    max_retries: int = DEFAULT_MAX_RETRIES
    user_agent: str = USER_AGENT
    default_headers: Dict[str, str] = field(default_factory=dict)
    workspace_id: Optional[str] = None
    idempotency_key: Optional[str] = None

    def __post_init__(self) -> None:
        if self.idempotency_key is not None and (
            not isinstance(self.idempotency_key, str)
            or not re.fullmatch(r"[\x21-\x7e]{1,255}", self.idempotency_key)
        ):
            raise ConfigurationError(
                "An idempotency key must be 1 to 255 letters, digits or symbols, without spaces."
            )
        if self.workspace_id is None:
            self.workspace_id = next(
                (v for k, v in self.default_headers.items() if k.lower() == "x-signsecure-workspace-id"),
                None,
            )
        if self.workspace_id is not None and (
            not isinstance(self.workspace_id, str)
            or not self.workspace_id
            or self.workspace_id == "slug:"
            or re.search(r"[^\x21-\x7e]|,", self.workspace_id)
        ):
            raise ConfigurationError("Expected a workspace ID, slug:<slug>, or personal.")

    @classmethod
    def resolve(
        cls,
        *,
        api_key: Optional[str] = None,
        workspace_id: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        user_agent: Optional[str] = None,
        default_headers: Optional[Dict[str, str]] = None,
    ) -> "ClientConfig":
        """Resolve configuration from explicit values, env fallback, and defaults.

        Args:
            api_key: The API key. If omitted, the ``SIGNSECURE_API_KEY``
                environment variable is used.
            workspace_id: Workspace ID, slug:<slug>, or personal. Omit to use the key’s default scope.
            base_url: Override the base URL. Defaults to production. A trailing
                slash is trimmed.
            timeout: Per-request timeout in seconds. Defaults to 30.
            max_retries: Maximum retries per GET request. Defaults to 2.
            user_agent: Override the ``User-Agent`` header.
            default_headers: Extra headers to merge into every request.

        Returns:
            A validated :class:`ClientConfig`.

        Raises:
            ConfigurationError: If no API key is provided or found in the
                environment, or if ``timeout``/``max_retries`` are invalid.
        """
        resolved_key = api_key or os.environ.get(API_KEY_ENV_VAR)
        if not resolved_key:
            raise ConfigurationError(
                "A SignSecure API key is required. Pass api_key=... or set the "
                f"{API_KEY_ENV_VAR} environment variable."
            )

        resolved_base = (base_url or DEFAULT_BASE_URL).rstrip("/")
        if not resolved_base:
            raise ConfigurationError("base_url must not be empty.")

        resolved_timeout = DEFAULT_TIMEOUT if timeout is None else float(timeout)
        if resolved_timeout <= 0:
            raise ConfigurationError("timeout must be a positive number of seconds.")

        resolved_retries = (
            DEFAULT_MAX_RETRIES if max_retries is None else int(max_retries)
        )
        if resolved_retries < 0:
            raise ConfigurationError("max_retries must be zero or greater.")

        return cls(
            api_key=resolved_key,
            workspace_id=workspace_id,
            base_url=resolved_base,
            timeout=resolved_timeout,
            max_retries=resolved_retries,
            user_agent=user_agent or USER_AGENT,
            default_headers=dict(default_headers or {}),
        )
