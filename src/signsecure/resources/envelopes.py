"""The ``envelopes`` resource: the core envelope lifecycle.

Covers create, list (paginated), get, update, delete, upload-URL minting,
download-URL retrieval, send, status polling, cancel — plus the
``create_and_upload`` convenience helper that creates an envelope and uploads its
PDF in one call.
"""

from __future__ import annotations

from typing import Mapping, Optional, Union, cast

from .. import enums
from .._serde import enum_value
from ..errors import NetworkError, SignSecureError
from ..models import (
    CancelSigningResponse,
    CreateEnvelopeRequest,
    CreateEnvelopeResponse,
    DownloadUrl,
    Envelope,
    EnvelopeSummary,
    GenerateUploadUrlResponse,
    SendEnvelopeResponse,
    SigningProgress,
    UpdateEnvelopeRequest,
    UpdateEnvelopeResponse,
)
from ..pagination import Page
from ..path_segments import encode_path_segment
from .base import FileInput, Resource

__all__ = ["EnvelopesResource"]

#: Accepted status filter for :meth:`EnvelopesResource.list`.
_StatusFilter = Union[enums.EnvelopeStatus, str, None]


class EnvelopesResource(Resource):
    """Envelope lifecycle operations. Accessed as ``client.envelopes``."""

    def create(self, body: CreateEnvelopeRequest) -> CreateEnvelopeResponse:
        """Create a draft envelope (``POST /envelopes``).

        The response includes a presigned :class:`PresignedPostUpload` you use to
        upload the PDF (see :meth:`create_and_upload` for a one-call helper).

        Args:
            body: The envelope to create.

        Returns:
            The created envelope, including its upload target.

        Raises:
            signsecure.errors.ValidationError: If the request is invalid (400/422).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.RateLimitError: If the usage limit is exceeded.
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("POST", "/envelopes", body=body.to_dict())
        return CreateEnvelopeResponse.from_dict(cast(Mapping[str, object], data or {}))

    def list(
        self,
        *,
        page: Optional[int] = None,
        limit: Optional[int] = None,
        status: _StatusFilter = None,
        search: Optional[str] = None,
    ) -> Page[EnvelopeSummary]:
        """List envelopes (``GET /envelopes``), paginated.

        Args:
            page: 1-indexed page number (default 1 server-side).
            limit: Page size (default 50, max 100 server-side).
            status: Optional status filter (``EnvelopeStatus`` or raw string).
            search: Optional free-text search over envelope titles.

        Returns:
            A :class:`~signsecure.pagination.Page` of
            :class:`~signsecure.models.EnvelopeSummary`. Call
            :meth:`~signsecure.pagination.Page.auto_paging_iter` to walk every
            page transparently.

        Raises:
            signsecure.errors.ValidationError: If a query param is invalid (400).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.RateLimitError: If the usage limit is exceeded.
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "GET",
            "/envelopes",
            query={
                "page": page,
                "limit": limit,
                "status": enum_value(status),
                "search": search,
            },
        )
        return Page.from_response(
            cast(Mapping[str, object], data or {}),
            EnvelopeSummary.from_dict,
            fetch_page=lambda n: self.list(
                page=n, limit=limit, status=status, search=search
            ),
        )

    def get(self, envelope_id: str) -> Envelope:
        """Fetch a single envelope (``GET /envelopes/{envelopeId}``).

        Args:
            envelope_id: The envelope id.

        Returns:
            The :class:`~signsecure.models.Envelope`.

        Raises:
            signsecure.errors.NotFoundError: If the envelope does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.PermissionError: If access is denied (403).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("GET", f"/envelopes/{encode_path_segment(envelope_id)}")
        return Envelope.from_dict(cast(Mapping[str, object], data or {}))

    def update(
        self, envelope_id: str, body: UpdateEnvelopeRequest
    ) -> UpdateEnvelopeResponse:
        """Update an envelope's title (``PATCH /envelopes/{envelopeId}``).

        Args:
            envelope_id: The envelope id.
            body: The new title.

        Returns:
            The updated ``id``, ``title``, and ``updatedAt``.

        Raises:
            signsecure.errors.ValidationError: If the body is invalid (400/422).
            signsecure.errors.NotFoundError: If the envelope does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "PATCH", f"/envelopes/{encode_path_segment(envelope_id)}", body=body.to_dict()
        )
        return UpdateEnvelopeResponse.from_dict(cast(Mapping[str, object], data or {}))

    def delete(self, envelope_id: str) -> None:
        """Delete an envelope (``DELETE /envelopes/{envelopeId}``).

        Args:
            envelope_id: The envelope id.

        Returns:
            ``None`` — the API responds ``204 No Content``.

        Raises:
            signsecure.errors.NotFoundError: If the envelope does not exist (404).
            signsecure.errors.ValidationError: If it cannot be deleted in its
                current status (400 ``INVALID_STATUS``).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        self._transport.request_json("DELETE", f"/envelopes/{encode_path_segment(envelope_id)}")

    def generate_upload_url(self, envelope_id: str) -> GenerateUploadUrlResponse:
        """Mint a fresh presigned upload URL (``POST /envelopes/{id}/uploads``).

        Use this to re-upload the PDF after the original upload URL from
        :meth:`create` has expired.

        Args:
            envelope_id: The envelope id.

        Returns:
            A fresh presigned upload target plus ``fileKey``, ``expiresIn``, and
            ``maxFileSize``.

        Raises:
            signsecure.errors.NotFoundError: If the envelope does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "POST", f"/envelopes/{encode_path_segment(envelope_id)}/uploads", body={}
        )
        return GenerateUploadUrlResponse.from_dict(
            cast(Mapping[str, object], data or {})
        )

    def get_download_url(self, envelope_id: str) -> DownloadUrl:
        """Get a presigned download URL (``GET /envelopes/{envelopeId}/file``).

        Args:
            envelope_id: The envelope id.

        Returns:
            A :class:`~signsecure.models.DownloadUrl` with ``url``, ``expiresIn``,
            and ``fileName``.

        Raises:
            signsecure.errors.NotFoundError: If the envelope or file is missing (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("GET", f"/envelopes/{encode_path_segment(envelope_id)}/file")
        return DownloadUrl.from_dict(cast(Mapping[str, object], data or {}))

    def send(self, envelope_id: str) -> SendEnvelopeResponse:
        """Send an envelope for signing (``POST /envelopes/{envelopeId}/send``).

        Args:
            envelope_id: The envelope id.

        Returns:
            A :class:`~signsecure.models.SendEnvelopeResponse` with the new status
            and per-recipient action URLs.

        Raises:
            signsecure.errors.ValidationError: If the envelope cannot be sent —
                e.g. no recipients, or an invalid signature placement (400).
            signsecure.errors.NotFoundError: If the envelope does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.RateLimitError: If the usage limit is exceeded.
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "POST", f"/envelopes/{encode_path_segment(envelope_id)}/send", body={}
        )
        return SendEnvelopeResponse.from_dict(cast(Mapping[str, object], data or {}))

    def get_status(self, envelope_id: str) -> SigningProgress:
        """Poll signing progress (``GET /envelopes/{envelopeId}/status``).

        Args:
            envelope_id: The envelope id.

        Returns:
            A :class:`~signsecure.models.SigningProgress` with completion counts
            and per-recipient status.

        Raises:
            signsecure.errors.NotFoundError: If the envelope does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("GET", f"/envelopes/{encode_path_segment(envelope_id)}/status")
        return SigningProgress.from_dict(cast(Mapping[str, object], data or {}))

    def cancel(self, envelope_id: str) -> CancelSigningResponse:
        """Cancel a sent envelope (``POST /envelopes/{envelopeId}/cancel``).

        Args:
            envelope_id: The envelope id.

        Returns:
            A :class:`~signsecure.models.CancelSigningResponse`; the resulting
            status is typically ``rejected``.

        Raises:
            signsecure.errors.ValidationError: If it cannot be cancelled in its
                current status (400 ``INVALID_STATUS``).
            signsecure.errors.NotFoundError: If the envelope does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "POST", f"/envelopes/{encode_path_segment(envelope_id)}/cancel", body={}
        )
        return CancelSigningResponse.from_dict(cast(Mapping[str, object], data or {}))

    def create_and_upload(
        self,
        file: FileInput,
        body: CreateEnvelopeRequest,
        *,
        content_type: str = "application/pdf",
    ) -> CreateEnvelopeResponse:
        """Create an envelope and upload its PDF in one call (convenience helper).

        Calls :meth:`create`, then performs the presigned S3 multipart POST using
        the returned upload target (fields first, ``file`` part last). On success
        the original :class:`CreateEnvelopeResponse` is returned so the caller has
        the envelope ``id`` and ``fileKey``.

        Args:
            file: The PDF to upload — a filesystem path, raw ``bytes``, or an open
                binary stream.
            body: The envelope to create. ``body.file_name`` should match the PDF.
            content_type: The uploaded file's content type; PDFs only.

        Returns:
            The created envelope (same object :meth:`create` returned).

        Raises:
            signsecure.errors.ValidationError: If the create request is invalid.
            signsecure.errors.NetworkError: If the S3 upload fails. The draft
                envelope still exists server-side — retry the upload with a fresh
                URL from :meth:`generate_upload_url`.
            signsecure.errors.TimeoutError: If a request times out.
            signsecure.errors.ApiError: On any other non-2xx create response.
            OSError: If ``file`` is a path that cannot be read.
        """
        file_bytes = self._read_file_bytes(file)
        response = self.create(body)
        try:
            self._transport.upload_file(
                response.upload.url,
                response.upload.fields,
                file_bytes,
                file_name=body.file_name,
                content_type=content_type,
            )
        except SignSecureError as exc:
            raise NetworkError(
                f"Envelope '{response.id}' was created but the PDF upload failed: "
                f"{exc}. Retry the upload with a fresh URL from "
                f"generate_upload_url('{response.id}').",
                cause=exc,
            ) from exc
        return response
