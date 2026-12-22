"""The ``form_fields`` resource: place interactive fields and read filled values.

Note the two read endpoints (:meth:`list` and :meth:`get_values`) return a flat
``{ items, total }` shape — **not** a paginated ``pageInfo`` — so they return
:class:`FormFieldList` / :class:`FilledValueList` rather than a
:class:`~sign_pad.pagination.Page`.
"""

from __future__ import annotations

from typing import Mapping, cast

from ..models import (
    FilledValueList,
    FormFieldList,
    SaveFieldsRequest,
    SaveFieldsResponse,
)
from ..path_segments import encode_path_segment
from .base import Resource

__all__ = ["FormFieldsResource"]


class FormFieldsResource(Resource):
    """Form-field operations. Accessed as ``client.form_fields``."""

    def save(self, envelope_id: str, body: SaveFieldsRequest) -> SaveFieldsResponse:
        """Save form fields on an envelope (``POST /envelopes/{id}/fields``).

        By default fields **replace** the existing set (``replace_existing``
        defaults to ``True`` server-side); set it to ``False`` to append.

        Args:
            envelope_id: The envelope id.
            body: The fields to save.

        Returns:
            A :class:`~sign_pad.models.SaveFieldsResponse` with the full field
            list and total after saving.

        Raises:
            sign_pad.errors.ValidationError: If a field is invalid, or a
                ``recipientId`` does not exist on the envelope (400).
            sign_pad.errors.NotFoundError: If the envelope does not exist (404).
            sign_pad.errors.AuthenticationError: If the API key is invalid (401).
            sign_pad.errors.ApiError: On any other non-2xx response.
            sign_pad.errors.NetworkError: On a transport failure.
            sign_pad.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "POST", f"/envelopes/{encode_path_segment(envelope_id)}/fields", body=body.to_dict()
        )
        return SaveFieldsResponse.from_dict(cast(Mapping[str, object], data or {}))

    def list(self, envelope_id: str) -> FormFieldList:
        """List an envelope's form fields (``GET /envelopes/{id}/fields``).

        Args:
            envelope_id: The envelope id.

        Returns:
            A :class:`~sign_pad.models.FormFieldList` (``items`` + ``total``).
            This endpoint is not paginated.

        Raises:
            sign_pad.errors.NotFoundError: If the envelope does not exist (404).
            sign_pad.errors.AuthenticationError: If the API key is invalid (401).
            sign_pad.errors.ApiError: On any other non-2xx response.
            sign_pad.errors.NetworkError: On a transport failure.
            sign_pad.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("GET", f"/envelopes/{encode_path_segment(envelope_id)}/fields")
        return FormFieldList.from_dict(cast(Mapping[str, object], data or {}))

    def delete_all(self, envelope_id: str) -> None:
        """Delete all form fields on an envelope (``DELETE /envelopes/{id}/fields``).

        Args:
            envelope_id: The envelope id.

        Returns:
            ``None`` — the API responds ``204 No Content``.

        Raises:
            sign_pad.errors.NotFoundError: If the envelope does not exist (404).
            sign_pad.errors.AuthenticationError: If the API key is invalid (401).
            sign_pad.errors.ApiError: On any other non-2xx response.
            sign_pad.errors.NetworkError: On a transport failure.
            sign_pad.errors.TimeoutError: If the request times out.
        """
        self._transport.request_json("DELETE", f"/envelopes/{encode_path_segment(envelope_id)}/fields")

    def delete(self, envelope_id: str, field_id: str) -> None:
        """Delete a single form field (``DELETE /envelopes/{id}/fields/{fieldId}``).

        Args:
            envelope_id: The envelope id.
            field_id: The field id to delete.

        Returns:
            ``None`` — the API responds ``204 No Content``.

        Raises:
            sign_pad.errors.NotFoundError: If the envelope or field is missing (404).
            sign_pad.errors.AuthenticationError: If the API key is invalid (401).
            sign_pad.errors.ApiError: On any other non-2xx response.
            sign_pad.errors.NetworkError: On a transport failure.
            sign_pad.errors.TimeoutError: If the request times out.
        """
        self._transport.request_json(
            "DELETE", f"/envelopes/{encode_path_segment(envelope_id)}/fields/{encode_path_segment(field_id)}"
        )

    def get_values(self, envelope_id: str) -> FilledValueList:
        """Get filled field values (``GET /envelopes/{id}/fields/values``).

        Args:
            envelope_id: The envelope id.

        Returns:
            A :class:`~sign_pad.models.FilledValueList` (``items`` + ``total``).
            Each :class:`~sign_pad.models.FilledValue` carries an untyped
            ``value``. This endpoint is not paginated.

        Raises:
            sign_pad.errors.NotFoundError: If the envelope does not exist (404).
            sign_pad.errors.AuthenticationError: If the API key is invalid (401).
            sign_pad.errors.ApiError: On any other non-2xx response.
            sign_pad.errors.NetworkError: On a transport failure.
            sign_pad.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "GET", f"/envelopes/{encode_path_segment(envelope_id)}/fields/values"
        )
        return FilledValueList.from_dict(cast(Mapping[str, object], data or {}))
