"""The ``credits`` resource: balance, ledger, and usage reporting."""

from __future__ import annotations

from typing import Mapping, Optional, Union, cast

from .. import enums
from .._serde import enum_value
from ..models import CreditBalance, CreditTransaction, CreditUsage
from ..pagination import Page
from .base import Resource

__all__ = ["CreditsResource"]

#: Accepted transaction-type filter for :meth:`CreditsResource.list_transactions`.
_TypeFilter = Union[enums.CreditTransactionType, str, None]


class CreditsResource(Resource):
    """Credit operations. Accessed as ``client.credits``."""

    def get_balance(self) -> CreditBalance:
        """Get the current credit balance (``GET /credits/balance``).

        The returned :class:`~signsecure.models.CreditBalance` is discriminated by
        its ``context`` (``personal`` vs ``organization``); inspect ``is_personal``
        / ``is_organization`` and the populated fields.

        Returns:
            The credit balance.

        Raises:
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.PermissionError: If access is denied (403).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("GET", "/credits/balance")
        return CreditBalance.from_dict(cast(Mapping[str, object], data or {}))

    def list_transactions(
        self,
        *,
        page: Optional[int] = None,
        limit: Optional[int] = None,
        type: _TypeFilter = None,
    ) -> Page[CreditTransaction]:
        """List credit-ledger transactions (``GET /credits/transactions``), paginated.

        Args:
            page: 1-indexed page number (default 1 server-side).
            limit: Page size (default 50, max 100 server-side).
            type: Optional filter: ``consume``, ``add``, or ``refund``.

        Returns:
            A :class:`~signsecure.pagination.Page` of
            :class:`~signsecure.models.CreditTransaction`. Call
            :meth:`~signsecure.pagination.Page.auto_paging_iter` to walk every page.

        Raises:
            signsecure.errors.ValidationError: If a query param is invalid (400).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "GET",
            "/credits/transactions",
            query={"page": page, "limit": limit, "type": enum_value(type)},
        )
        return Page.from_response(
            cast(Mapping[str, object], data or {}),
            CreditTransaction.from_dict,
            fetch_page=lambda n: self.list_transactions(page=n, limit=limit, type=type),
        )

    def get_usage(
        self,
        *,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> CreditUsage:
        """Get aggregated credit usage over a date range (``GET /credits/usage``).

        Args:
            start_date: Period start, ``YYYY-MM-DD``.
            end_date: Period end, ``YYYY-MM-DD``.

        Returns:
            A :class:`~signsecure.models.CreditUsage` with the total and a
            per-category breakdown.

        Raises:
            signsecure.errors.ValidationError: If the date range is invalid (400).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "GET",
            "/credits/usage",
            query={"startDate": start_date, "endDate": end_date},
        )
        return CreditUsage.from_dict(cast(Mapping[str, object], data or {}))
