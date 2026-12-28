"""The top-level :class:`SignSecureClient`.

The client
resolves configuration, owns the shared :class:`~sign_pad.transport.Transport`,
and exposes the ``version`` constant. It provides resource
accessors (``health``, ``envelopes``, ``recipients``, ``form_fields``,
``templates``, ``credits``, ``workflows``), each of which drives requests through
:attr:`SignSecureClient.transport` — so resource clients never touch HTTP,
retries, or error parsing directly.
"""

from __future__ import annotations

import copy
import dataclasses
from types import TracebackType
from typing import Dict, Optional, Type

from ._version import VERSION
from .config import ClientConfig
from .resources import (
    CreditsResource,
    EnvelopesResource,
    FormFieldsResource,
    HealthResource,
    RecipientsResource,
    TemplatesResource,
    WorkflowsResource,
)
from .transport import Transport

__all__ = ["SignSecureClient", "VERSION"]


class SignSecureClient:
    """A configured client for the SignSecure e-signature API.

    Example:
        >>> from sign_pad import SignSecureClient
        >>> client = SignSecureClient(api_key="signsecure_...")
        >>> client.version
        '1.2.0'

    The API key falls back to the ``SIGNSECURE_API_KEY`` environment variable
    when not passed explicitly. All other options are code-configured.

    Attributes:
        version: The SDK semantic version, ``"1.2.0"``.
    """

    #: The SDK semantic version, exposed as an instance attribute for convenience.
    version: str = VERSION

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        workspace_id: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        user_agent: Optional[str] = None,
        default_headers: Optional[Dict[str, str]] = None,
        transport: Optional[Transport] = None,
    ) -> None:
        """Construct a client.

        Args:
            api_key: Your API key (``signsecure_...``). Falls back to the
                ``SIGNSECURE_API_KEY`` environment variable.
            workspace_id: Workspace ID, slug:<slug>, or personal. Omit to use the key’s default scope.
            base_url: Override the base URL. Defaults to
                ``https://api.signpad.signsecure.in/api/v1``. Use
                ``http://localhost:3000/api/v1`` for local development.
            timeout: Per-request timeout in seconds. Defaults to 30.
            max_retries: Maximum retries per GET request. Defaults to 2 (up to 3
                total attempts).
            user_agent: Override the ``User-Agent`` header. The base
                ``signsecure-python/<version>`` token should be preserved.
            default_headers: Extra headers merged into every request. These
                cannot override ``Authorization``.
            transport: Inject a custom transport (primarily for testing). When
                omitted, one is built from the resolved configuration.

        Raises:
            sign_pad.config.ConfigurationError: If no API key can be resolved
                or a numeric option is invalid.
        """
        self._config: ClientConfig = ClientConfig.resolve(
            api_key=api_key,
            workspace_id=workspace_id,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            user_agent=user_agent,
            default_headers=default_headers,
        )
        self._connect(transport or Transport(self._config))

    def _connect(self, transport: Transport) -> None:
        """Point the client and its resource accessors at ``transport``."""
        self._transport: Transport = transport
        self._health: HealthResource = HealthResource(self._transport)
        self._envelopes: EnvelopesResource = EnvelopesResource(self._transport)
        self._recipients: RecipientsResource = RecipientsResource(self._transport)
        self._form_fields: FormFieldsResource = FormFieldsResource(self._transport)
        self._templates: TemplatesResource = TemplatesResource(self._transport)
        self._credits: CreditsResource = CreditsResource(self._transport)
        self._workflows: WorkflowsResource = WorkflowsResource(self._transport)

    def with_idempotency_key(self, key: str) -> "SignSecureClient":
        """Return a client that sends ``Idempotency-Key`` with every POST.

        The same call can then be repeated safely for 24 hours: a repeated
        request gets the first answer and does nothing new. Use one key for one
        action, such as sending one document, and keep it until that action has
        succeeded.

        Example:
            >>> client.with_idempotency_key("order-1042-send").envelopes.send(id)

        Args:
            key: 1 to 255 letters, digits or symbols, without spaces.

        Raises:
            sign_pad.config.ConfigurationError: If the key is invalid.
        """
        client = copy.copy(self)
        client._config = dataclasses.replace(self._config, idempotency_key=key)
        client._connect(self._transport.with_config(client._config))
        return client

    @property
    def config(self) -> ClientConfig:
        """The resolved, read-only client configuration."""
        return self._config

    @property
    def health(self) -> HealthResource:
        """The :class:`~sign_pad.resources.HealthResource` (health + API info)."""
        return self._health

    @property
    def envelopes(self) -> EnvelopesResource:
        """The :class:`~sign_pad.resources.EnvelopesResource` (envelope lifecycle)."""
        return self._envelopes

    @property
    def recipients(self) -> RecipientsResource:
        """The :class:`~sign_pad.resources.RecipientsResource` (recipients)."""
        return self._recipients

    @property
    def form_fields(self) -> FormFieldsResource:
        """The :class:`~sign_pad.resources.FormFieldsResource` (form fields)."""
        return self._form_fields

    @property
    def templates(self) -> TemplatesResource:
        """The :class:`~sign_pad.resources.TemplatesResource` (templates)."""
        return self._templates

    @property
    def credits(self) -> CreditsResource:
        """The :class:`~sign_pad.resources.CreditsResource` (credits)."""
        return self._credits

    @property
    def workflows(self) -> WorkflowsResource:
        """Reusable workflow definitions and launches."""
        return self._workflows


    @property
    def transport(self) -> Transport:
        """The shared transport used by resource clients to issue requests."""
        return self._transport

    @property
    def base_url(self) -> str:
        """The configured base URL (trailing slash trimmed)."""
        return self._config.base_url

    def __enter__(self) -> "SignSecureClient":
        """Enter a ``with`` block, returning ``self``."""
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_value: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        """Exit a ``with`` block. No persistent connections are held to close."""
        return None

    def __repr__(self) -> str:
        """Return a debug representation that never leaks the API key."""
        return (
            f"SignSecureClient(base_url={self._config.base_url!r}, "
            f"timeout={self._config.timeout}, "
            f"max_retries={self._config.max_retries})"
        )
