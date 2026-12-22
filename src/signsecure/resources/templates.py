"""The ``templates`` resource: reusable envelope templates.

Covers create, list (paginated), get, update, delete, create-envelope-from-
template, and duplicate — plus the ``create_and_upload`` convenience helper,
which mirrors ``envelopes.create_and_upload`` (``POST /templates`` also returns a
presigned upload target).
"""

from __future__ import annotations

from typing import Mapping, Optional, Union, cast

from .. import enums
from .._serde import enum_value
from ..errors import NetworkError, SignSecureError
from ..models import (
    CreateEnvelopeFromTemplateRequest,
    CreateEnvelopeFromTemplateResponse,
    CreateTemplateRequest,
    CreateTemplateResponse,
    DuplicateTemplateRequest,
    DuplicateTemplateResponse,
    Template,
    TemplateSummary,
    UpdateTemplateRequest,
    UpdateTemplateResponse,
)
from ..pagination import Page
from ..path_segments import encode_path_segment
from .base import FileInput, Resource

__all__ = ["TemplatesResource"]

#: Accepted status filter for :meth:`TemplatesResource.list`.
_StatusFilter = Union[enums.TemplateStatus, str, None]


class TemplatesResource(Resource):
    """Template operations. Accessed as ``client.templates``."""

    def create(self, body: CreateTemplateRequest) -> CreateTemplateResponse:
        """Create a template (``POST /templates``).

        The response includes a presigned upload target for the template's PDF;
        see :meth:`create_and_upload` for a one-call helper.

        Args:
            body: The template to create.

        Returns:
            The created template, including its upload target.

        Raises:
            signsecure.errors.ValidationError: If the request is invalid (400/422).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.RateLimitError: If the usage limit is exceeded.
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("POST", "/templates", body=body.to_dict())
        return CreateTemplateResponse.from_dict(cast(Mapping[str, object], data or {}))

    def list(
        self,
        *,
        page: Optional[int] = None,
        limit: Optional[int] = None,
        status: _StatusFilter = None,
        search: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_order: Optional[str] = None,
    ) -> Page[TemplateSummary]:
        """List templates (``GET /templates``), paginated.

        Args:
            page: 1-indexed page number (default 1 server-side).
            limit: Page size (default 50, max 100 server-side).
            status: Optional status filter (``active`` or ``archived``).
            search: Optional free-text search over template names.
            sort_by: Sort key: ``name``, ``createdAt``, or ``usageCount``.
            sort_order: Sort direction: ``asc`` or ``desc``.

        Returns:
            A :class:`~signsecure.pagination.Page` of
            :class:`~signsecure.models.TemplateSummary`. Call
            :meth:`~signsecure.pagination.Page.auto_paging_iter` to walk every page.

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
            "/templates",
            query={
                "page": page,
                "limit": limit,
                "status": enum_value(status),
                "search": search,
                "sortBy": sort_by,
                "sortOrder": sort_order,
            },
        )
        return Page.from_response(
            cast(Mapping[str, object], data or {}),
            TemplateSummary.from_dict,
            fetch_page=lambda n: self.list(
                page=n,
                limit=limit,
                status=status,
                search=search,
                sort_by=sort_by,
                sort_order=sort_order,
            ),
        )

    def get(self, template_id: str) -> Template:
        """Fetch a single template (``GET /templates/{templateId}``).

        Args:
            template_id: The template id.

        Returns:
            The :class:`~signsecure.models.Template`.

        Raises:
            signsecure.errors.NotFoundError: If the template does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json("GET", f"/templates/{encode_path_segment(template_id)}")
        return Template.from_dict(cast(Mapping[str, object], data or {}))

    def update(
        self, template_id: str, body: UpdateTemplateRequest
    ) -> UpdateTemplateResponse:
        """Update a template (``PATCH /templates/{templateId}``).

        Args:
            template_id: The template id.
            body: The fields to change (all optional).

        Returns:
            An :class:`~signsecure.models.UpdateTemplateResponse`.

        Raises:
            signsecure.errors.ValidationError: If the body is invalid (400/422).
            signsecure.errors.NotFoundError: If the template does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "PATCH", f"/templates/{encode_path_segment(template_id)}", body=body.to_dict()
        )
        return UpdateTemplateResponse.from_dict(cast(Mapping[str, object], data or {}))

    def delete(self, template_id: str) -> None:
        """Delete a template (``DELETE /templates/{templateId}``).

        Args:
            template_id: The template id.

        Returns:
            ``None`` — the API responds ``204 No Content``.

        Raises:
            signsecure.errors.NotFoundError: If the template does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        self._transport.request_json("DELETE", f"/templates/{encode_path_segment(template_id)}")

    def create_envelope(
        self, template_id: str, body: CreateEnvelopeFromTemplateRequest
    ) -> CreateEnvelopeFromTemplateResponse:
        """Create an envelope from a template (``POST /templates/{id}/documents``).

        Args:
            template_id: The source template id.
            body: The envelope title and the mapping from template recipient
                placeholders to concrete recipients.

        Returns:
            A :class:`~signsecure.models.CreateEnvelopeFromTemplateResponse` with
            the new ``envelopeId``.

        Raises:
            signsecure.errors.ValidationError: If the mapping or title is invalid (400).
            signsecure.errors.NotFoundError: If the template does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.RateLimitError: If the usage limit is exceeded.
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        data = self._transport.request_json(
            "POST", f"/templates/{encode_path_segment(template_id)}/documents", body=body.to_dict()
        )
        return CreateEnvelopeFromTemplateResponse.from_dict(
            cast(Mapping[str, object], data or {})
        )

    def duplicate(
        self,
        template_id: str,
        body: Optional[DuplicateTemplateRequest] = None,
    ) -> DuplicateTemplateResponse:
        """Duplicate a template (``POST /templates/{templateId}/copies``).

        Args:
            template_id: The template id to copy.
            body: An optional new name for the copy; defaults server-side.

        Returns:
            A :class:`~signsecure.models.DuplicateTemplateResponse` for the new copy.

        Raises:
            signsecure.errors.NotFoundError: If the template does not exist (404).
            signsecure.errors.AuthenticationError: If the API key is invalid (401).
            signsecure.errors.RateLimitError: If the usage limit is exceeded.
            signsecure.errors.ApiError: On any other non-2xx response.
            signsecure.errors.NetworkError: On a transport failure.
            signsecure.errors.TimeoutError: If the request times out.
        """
        payload = body.to_dict() if body is not None else {}
        data = self._transport.request_json(
            "POST", f"/templates/{encode_path_segment(template_id)}/copies", body=payload
        )
        return DuplicateTemplateResponse.from_dict(
            cast(Mapping[str, object], data or {})
        )

    def create_and_upload(
        self,
        file: FileInput,
        body: CreateTemplateRequest,
        *,
        content_type: str = "application/pdf",
    ) -> CreateTemplateResponse:
        """Create a template and upload its PDF in one call (convenience helper).

        Mirrors :meth:`EnvelopesResource.create_and_upload`: calls :meth:`create`,
        then performs the presigned S3 multipart POST (fields first, ``file``
        part last). Returns the original :class:`CreateTemplateResponse` on success.

        Args:
            file: The PDF to upload — a filesystem path, raw ``bytes``, or an open
                binary stream.
            body: The template to create. ``body.file_name`` should match the PDF.
            content_type: The uploaded file's content type; PDFs only.

        Returns:
            The created template (same object :meth:`create` returned).

        Raises:
            signsecure.errors.ValidationError: If the create request is invalid.
            signsecure.errors.NetworkError: If the S3 upload fails. The template
                still exists server-side; retry the upload with a fresh URL.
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
                f"Template '{response.id}' was created but the PDF upload failed: "
                f"{exc}. Retry the upload using the template's presigned URL.",
                cause=exc,
            ) from exc
        return response
