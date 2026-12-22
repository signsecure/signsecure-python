"""The ``recipients`` resource: manage envelope recipients and reminders."""

from __future__ import annotations

from typing import Mapping, cast

from ..models import (
    AddRecipientsRequest,
    AddRecipientsResponse,
    Recipient,
    SendReminderResponse,
)
from ..pagination import Page
from ..path_segments import encode_path_segment
from .base import Resource

__all__ = ["RecipientsResource"]


class RecipientsResource(Resource):
    """Recipient operations. Accessed as ``client.recipients``."""

    def add(
        self, envelope_id: str, body: AddRecipientsRequest
    ) -> AddRecipientsResponse:
        """Add recipients to an envelope (``POST /envelopes/{id}/recipients``).

        By default recipients are appended; set ``body.replace_existing`` to
        replace the current set instead.

        Args:
            envelope_id: The envelope id.
            body: The recipients to add.

        Returns:
            An :class:`~signsecure.models.AddRecipientsResponse` with the full
            recipient list after the add.

        Raises:
            signsecure.errors.ValidationError: If a recipient is invalid or a
                duplicate (400).
            signsecure.errors.NotFoundError: If the envelope does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "POST", f"/envelopes/{encode_path_segment(envelope_id)}/recipients", body=body.to_dict()
        )
        return AddRecipientsResponse.from_dict(cast(Mapping[str, object], data or {}))

    def list(self, envelope_id: str) -> Page[Recipient]:
        """List an envelope's recipients (``GET /envelopes/{id}/recipients``).

        The response includes a ``pageInfo``; the returned page exposes
        :meth:`~signsecure.pagination.Page.auto_paging_iter` to walk every page,
        though recipient lists rarely span more than one page.

        Args:
            envelope_id: The envelope id.

        Returns:
            A :class:`~signsecure.pagination.Page` of
            :class:`~signsecure.models.Recipient`.

        Raises:
            signsecure.errors.NotFoundError: If the envelope does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "GET", f"/envelopes/{encode_path_segment(envelope_id)}/recipients"
        )
        return Page.from_response(
            cast(Mapping[str, object], data or {}),
            Recipient.from_dict,
            fetch_page=lambda n: self._list_page(envelope_id, n),
        )

    def _list_page(self, envelope_id: str, page: int) -> Page[Recipient]:
        """Fetch a specific recipients page (used by auto-paging)."""
        data = self._transport.request_json(
            "GET", f"/envelopes/{encode_path_segment(envelope_id)}/recipients", query={"page": page}
        )
        return Page.from_response(
            cast(Mapping[str, object], data or {}),
            Recipient.from_dict,
            fetch_page=lambda n: self._list_page(envelope_id, n),
        )

    def remove(self, envelope_id: str, recipient_id: str) -> None:
        """Remove a recipient (``DELETE /envelopes/{id}/recipients/{recipientId}``).

        Args:
            envelope_id: The envelope id.
            recipient_id: The recipient id to remove.

        Returns:
            ``None`` — the API responds ``204 No Content``.

        Raises:
            signsecure.errors.NotFoundError: If the envelope or recipient is
                missing (404).
            signsecure.errors.ValidationError: If the recipient cannot be removed
                in the envelope's current status (400).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        self._transport.request_json(
            "DELETE", f"/envelopes/{encode_path_segment(envelope_id)}/recipients/{encode_path_segment(recipient_id)}"
        )

    def send_reminder(
        self, envelope_id: str, recipient_id: str
    ) -> SendReminderResponse:
        """Send a signing reminder to a recipient.

        ``POST /envelopes/{id}/recipients/{recipientId}/reminders``.

        Args:
            envelope_id: The envelope id.
            recipient_id: The recipient id to remind.

        Returns:
            A :class:`~signsecure.models.SendReminderResponse` with the cumulative
            reminder count.

        Raises:
            signsecure.errors.ValidationError: If a reminder cannot be sent — e.g.
                the envelope is not pending, or the recipient already signed (400).
            signsecure.errors.NotFoundError: If the envelope or recipient is
                missing (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.RateLimitError: If the usage limit is exceeded.
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "POST",
            f"/envelopes/{encode_path_segment(envelope_id)}/recipients/{encode_path_segment(recipient_id)}/reminders",
            body={},
        )
        return SendReminderResponse.from_dict(cast(Mapping[str, object], data or {}))
