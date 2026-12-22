"""The ``health`` resource: service health and API metadata."""

from __future__ import annotations

from typing import Mapping, cast

from ..models import ApiInfo, HealthStatus
from .base import Resource

__all__ = ["HealthResource"]


class HealthResource(Resource):
    """Health check and API-info operations.

    Accessed as ``client.health``.
    """

    def check(self) -> HealthStatus:
        """Check service health (``GET /health``, unauthenticated).

        This is the only operation that does not send the ``Authorization``
        header — it works even without a valid API key.

        Returns:
            A :class:`~sign_pad.models.HealthStatus` with ``status``,
            ``timestamp``, and ``version``.

        Raises:
            sign_pad.errors.ServerError: On a 5xx response.
            sign_pad.errors.NetworkError: On a transport failure.
            sign_pad.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("GET", "/health", authenticated=False)
        return HealthStatus.from_dict(cast(Mapping[str, object], data or {}))

    def info(self) -> ApiInfo:
        """Fetch API metadata (``GET /``, authenticated).

        Returns:
            An :class:`~sign_pad.models.ApiInfo` describing the API name,
            version, resource endpoints, and documentation URL.

        Raises:
            sign_pad.errors.AuthenticationError: If the API key is invalid.
            sign_pad.errors.PermissionError: If the key lacks access.
            sign_pad.errors.ServerError: On a 5xx response.
            sign_pad.errors.NetworkError: On a transport failure.
            sign_pad.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("GET", "/")
        return ApiInfo.from_dict(cast(Mapping[str, object], data or {}))
