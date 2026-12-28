"""Typed data models for every SignSecure API schema.

Each model is a frozen-friendly :func:`dataclasses.dataclass` with full type
hints, Google-style docstrings, and a matched :meth:`from_dict` / :meth:`to_dict`
pair. Member names are idiomatic ``snake_case``; the ``from_dict``/``to_dict``
methods translate to and from the exact camelCase JSON keys the API uses, so the
wire contract in ``apps/docs/openapi/sign_pad.json`` is preserved precisely.

Enum-typed fields accept either a real enum member or (for forward
compatibility) a raw ``str`` when the server sends a value this SDK version does
not yet know — see :func:`sign_pad.enums.parse_enum`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Union, cast

from . import enums
from ._serde import (
    drop_none,
    enum_value,
    get_bool,
    get_float,
    get_int,
    get_str,
    map_list,
    serialize_list,
)

__all__ = [
    "PageInfo",
    "Position",
    "SignaturePlacement",
    "RecipientInput",
    "WorkflowConfig",
    "CreateEnvelopeRequest",
    "PresignedPostUpload",
    "CreateEnvelopeResponse",
    "Envelope",
    "EnvelopeSummary",
    "Recipient",
    "AddRecipientsRequest",
    "FieldValidationRules",
    "RadioOption",
    "RadioGroupConfig",
    "FormFieldInput",
    "FormField",
    "SaveFieldsRequest",
    "SendEnvelopeRequest",
    "SendEnvelopeResponse",
    "SigningProgress",
    "FilledValue",
    "CreateTemplateRequest",
    "CreateTemplateResponse",
    "Template",
    "TemplateSummary",
    "CreditTransaction",
    "CreditBalance",
    "CreditUsage",
    "HealthStatus",
    "ApiInfo",
    "UpdateEnvelopeRequest",
    "UpdateEnvelopeResponse",
    "GenerateUploadUrlResponse",
    "DownloadUrl",
    "CancelSigningResponse",
    "AddRecipientsResponse",
    "SaveFieldsResponse",
    "FormFieldList",
    "FilledValueList",
    "SendReminderResponse",
    "RecipientMappingEntry",
    "TemplatePrefillValue",
    "UpdateTemplateRequest",
    "UpdateTemplateResponse",
    "CreateEnvelopeFromTemplateRequest",
    "CreateEnvelopeFromTemplateResponse",
    "DuplicateTemplateRequest",
    "DuplicateTemplateResponse",
    "WorkflowDefinition",
    "WorkflowVersion",
    "WorkflowRun",
]

# Convenient aliases for enum-or-raw-string fields (unknown-enum forward compat).
_EnvelopeStatusValue = Union[enums.EnvelopeStatus, str]
_RecipientRoleValue = Union[enums.RecipientRole, str]
_SignatureMethodValue = Union[enums.SignatureMethod, str]
_VerificationMethodValue = Union[enums.VerificationMethod, str]
_WorkflowModeValue = Union[enums.WorkflowMode, str]
_EmailPrefValue = Union[enums.EmailNotificationPreference, str]
_WhatsappPrefValue = Union[enums.WhatsappNotificationPreference, str]
_FieldTypeValue = Union[enums.FieldType, str]
_RecipientStatusValue = Union[enums.RecipientStatus, str]
_TemplateStatusValue = Union[enums.TemplateStatus, str]
_CreditTypeValue = Union[enums.CreditTransactionType, str]
_CreditSourceValue = Union[enums.CreditSource, str]
_FontFamilyValue = Union[enums.FontFamily, str]
_FontWeightValue = Union[enums.FontWeight, str]
_FontStyleValue = Union[enums.FontStyle, str]
_RadioLayoutValue = Union[enums.RadioLayout, str]
_RadioDirectionValue = Union[enums.RadioDirection, str]
_TextPositionValue = Union[enums.TextPlacementPosition, str]


def _signature_methods(data: Mapping[str, Any]) -> Optional[List[_SignatureMethodValue]]:
    """Read the list of methods a recipient can choose from, or ``None``."""
    values = data.get("signatureMethods")
    if not isinstance(values, list):
        return None
    return [enums.parse_enum(enums.SignatureMethod, value) or "" for value in values]


def _signature_method_values(
    methods: Optional[Sequence[_SignatureMethodValue]],
) -> Optional[List[Any]]:
    return None if methods is None else [enum_value(method) for method in methods]


@dataclass
class WorkflowDefinition:
    """A reusable workflow definition. Version configuration remains JSON-compatible."""

    id: str
    organization_id: Optional[str]
    name: str
    description: Optional[str]
    status: str
    owner_id: str
    custodian_user_id: str
    latest_published_version: Optional[int]
    created_at: str
    updated_at: str
    versions: List["WorkflowVersion"] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WorkflowDefinition":
        return cls(
            id=str(data["id"]),
            organization_id=get_str(data, "organizationId"),
            name=str(data["name"]),
            description=get_str(data, "description"),
            status=str(data["status"]),
            owner_id=str(data["ownerId"]),
            custodian_user_id=str(data["custodianUserId"]),
            latest_published_version=get_int(data, "latestPublishedVersion"),
            created_at=str(data["createdAt"]),
            updated_at=str(data["updatedAt"]),
            versions=[
                WorkflowVersion.from_dict(item)
                for item in cast(List[Mapping[str, Any]], data.get("versions", []))
            ],
        )


@dataclass
class WorkflowVersion:
    """An immutable published (or mutable draft) workflow version."""

    id: str
    workflow_definition_id: str
    version: int
    status: str
    config: Dict[str, Any]
    created_by_id: str
    published_by_id: Optional[str]
    published_at: Optional[str]
    created_at: str
    updated_at: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WorkflowVersion":
        return cls(
            id=str(data["id"]),
            workflow_definition_id=str(data["workflowDefinitionId"]),
            version=int(data["version"]),
            status=str(data["status"]),
            config=dict(cast(Mapping[str, Any], data["config"])),
            created_by_id=str(data["createdById"]),
            published_by_id=get_str(data, "publishedById"),
            published_at=get_str(data, "publishedAt"),
            created_at=str(data["createdAt"]),
            updated_at=str(data["updatedAt"]),
        )


@dataclass
class WorkflowRun:
    """Envelope created by launching a reusable workflow."""

    envelope_id: str
    workflow_definition_id: str
    workflow_version_id: str
    approval_status: str
    dispatch: Optional[Dict[str, Any]] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WorkflowRun":
        return cls(
            envelope_id=str(data["envelopeId"]),
            workflow_definition_id=str(data["workflowDefinitionId"]),
            workflow_version_id=str(data["workflowVersionId"]),
            approval_status=str(data["approvalStatus"]),
            dispatch=data.get("dispatch"),
        )






# --------------------------------------------------------------------------- #
# Pagination
# --------------------------------------------------------------------------- #
@dataclass
class PageInfo:
    """Pagination metadata returned alongside a page of list results.

    Attributes:
        page: The 1-indexed page number of these results.
        limit: The page size that was applied.
        total: The total number of matching items across all pages.
        total_pages: The total number of pages available.
        has_next: Whether a page after this one exists.
        has_previous: Whether a page before this one exists.
    """

    page: int
    limit: int
    total: int
    total_pages: int
    has_next: bool
    has_previous: bool

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PageInfo":
        """Build a :class:`PageInfo` from its JSON representation."""
        return cls(
            page=int(data["page"]),
            limit=int(data["limit"]),
            total=int(data["total"]),
            total_pages=int(data["totalPages"]),
            has_next=bool(data["hasNext"]),
            has_previous=bool(data["hasPrevious"]),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "page": self.page,
            "limit": self.limit,
            "total": self.total,
            "totalPages": self.total_pages,
            "hasNext": self.has_next,
            "hasPrevious": self.has_previous,
        }


# --------------------------------------------------------------------------- #
# Signature placement
# --------------------------------------------------------------------------- #
@dataclass
class Position:
    """An absolute rectangle for coordinate-based signature placement.

    Attributes:
        page_number: 1-indexed page to place the signature on.
        x: Horizontal offset in points from the page's left edge.
        y: Vertical offset in points from the page's top edge.
        width: Rectangle width in points.
        height: Rectangle height in points.
    """

    page_number: int
    x: float
    y: float
    width: float
    height: float

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Position":
        """Build a :class:`Position` from its JSON representation."""
        return cls(
            page_number=int(data["pageNumber"]),
            x=float(data["x"]),
            y=float(data["y"]),
            width=float(data["width"]),
            height=float(data["height"]),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "pageNumber": self.page_number,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
        }


@dataclass
class SignaturePlacement:
    """Where a recipient's signature is placed, a discriminated union on ``type``.

    Two variants share this one struct:

    * ``type="text"`` — anchored to matched text. Uses ``search_text``, ``pages``,
      ``position``, ``gap``, ``width``, ``height``. Valid only with the
      ``electronic`` and ``aadhaar_otp`` signature methods.
    * ``type="coordinates"`` — absolute rectangles. Uses ``positions``. Required
      by the ``dsc_usb`` and ``all`` methods.

    Prefer the :meth:`text` and :meth:`coordinates` constructors. The SDK passes
    placements through without validating method compatibility (the server
    enforces it).

    Attributes:
        type: The discriminator, ``"text"`` or ``"coordinates"``.
        search_text: (text) The text to anchor the signature to.
        pages: (text) 1-indexed pages to search; omit/``[]``/``[0]`` means all.
        position: (text) Placement relative to matched text; default ``below``.
        gap: (text) Gap in points between text and signature; default ``0``.
        width: (text) Signature width in points; default ``200``.
        height: (text) Signature height in points; default ``50``.
        positions: (coordinates) Explicit placement rectangles.
    """

    type: str
    search_text: Optional[str] = None
    pages: Optional[List[int]] = None
    position: Optional[_TextPositionValue] = None
    gap: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    positions: Optional[List[Position]] = None

    @classmethod
    def text(
        cls,
        search_text: str,
        *,
        pages: Optional[List[int]] = None,
        position: Optional[_TextPositionValue] = None,
        gap: Optional[float] = None,
        width: Optional[float] = None,
        height: Optional[float] = None,
    ) -> "SignaturePlacement":
        """Create a text-anchored placement (``type="text"``)."""
        return cls(
            type="text",
            search_text=search_text,
            pages=pages,
            position=position,
            gap=gap,
            width=width,
            height=height,
        )

    @classmethod
    def coordinates(cls, positions: List[Position]) -> "SignaturePlacement":
        """Create a coordinate-based placement (``type="coordinates"``)."""
        return cls(type="coordinates", positions=positions)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SignaturePlacement":
        """Build a :class:`SignaturePlacement` from its JSON representation."""
        positions = map_list(data, "positions", Position.from_dict)
        return cls(
            type=str(data.get("type", "")),
            search_text=get_str(data, "searchText"),
            pages=list(data["pages"]) if isinstance(data.get("pages"), list) else None,
            position=enums.parse_enum(enums.TextPlacementPosition, data.get("position")),
            gap=get_float(data, "gap"),
            width=get_float(data, "width"),
            height=get_float(data, "height"),
            positions=positions,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape (only the relevant variant)."""
        out: Dict[str, Any] = {"type": self.type}
        if self.type == "coordinates":
            out["positions"] = serialize_list(self.positions)
            return drop_none(out)
        out["searchText"] = self.search_text
        out["pages"] = self.pages
        out["position"] = enum_value(self.position)
        out["gap"] = self.gap
        out["width"] = self.width
        out["height"] = self.height
        return drop_none(out)


# --------------------------------------------------------------------------- #
# Recipients & workflow
# --------------------------------------------------------------------------- #
@dataclass
class RecipientInput:
    """A recipient to add to an envelope or template (request shape).

    At least one of ``email`` or ``phone`` must be provided.

    Attributes:
        name: The recipient's display name. Required.
        email: The recipient's email address.
        phone: E.164 phone number (e.g. ``+14155552671``); used for WhatsApp.
        order: Signing order for sequential workflows.
        role: The recipient's role; defaults server-side to ``signer``.
        signature_method: The signing method for this recipient.
        verification_method: Identity verification method for this recipient.
        signature_placement: Where this recipient signs.
        id: Optional placeholder id used only in template context.
        signature_methods: The methods the signer can choose from, each listed
            once. Use it with ``signature_method="all"``.
    """

    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    order: Optional[int] = None
    role: Optional[_RecipientRoleValue] = None
    signature_method: Optional[_SignatureMethodValue] = None
    verification_method: Optional[_VerificationMethodValue] = None
    signature_placement: Optional[SignaturePlacement] = None
    id: Optional[str] = None
    signature_methods: Optional[Sequence[_SignatureMethodValue]] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RecipientInput":
        """Build a :class:`RecipientInput` from its JSON representation."""
        placement = data.get("signaturePlacement")
        return cls(
            name=str(data["name"]),
            email=get_str(data, "email"),
            phone=get_str(data, "phone"),
            order=get_int(data, "order"),
            role=enums.parse_enum(enums.RecipientRole, data.get("role")),
            signature_method=enums.parse_enum(
                enums.SignatureMethod, data.get("signatureMethod")
            ),
            verification_method=enums.parse_enum(
                enums.VerificationMethod, data.get("verificationMethod")
            ),
            signature_placement=(
                SignaturePlacement.from_dict(placement)
                if isinstance(placement, Mapping)
                else None
            ),
            id=get_str(data, "id"),
            signature_methods=_signature_methods(data),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "name": self.name,
                "email": self.email,
                "phone": self.phone,
                "order": self.order,
                "role": enum_value(self.role),
                "signatureMethod": enum_value(self.signature_method),
                "signatureMethods": _signature_method_values(self.signature_methods),
                "verificationMethod": enum_value(self.verification_method),
                "signaturePlacement": (
                    self.signature_placement.to_dict()
                    if self.signature_placement is not None
                    else None
                ),
                "id": self.id,
            }
        )


@dataclass
class WorkflowConfig:
    """Signing-workflow configuration for an envelope or template.

    Attributes:
        mode: Sequential or parallel signing.
        verification_method: Default identity verification method.
        message: Message shown to recipients.
        redirect_url: URL to redirect signers to after signing; the API appends
            ``envelopeId``, ``signerEmail``, ``role``, ``status`` and ``event``
            query params.
        email_notifications: Email notification preference; defaults to ``all``.
        whatsapp_notifications: WhatsApp notification preference; defaults to
            ``none``.
    """

    mode: Optional[_WorkflowModeValue] = None
    verification_method: Optional[_VerificationMethodValue] = None
    message: Optional[str] = None
    redirect_url: Optional[str] = None
    email_notifications: Optional[_EmailPrefValue] = None
    whatsapp_notifications: Optional[_WhatsappPrefValue] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WorkflowConfig":
        """Build a :class:`WorkflowConfig` from its JSON representation."""
        return cls(
            mode=enums.parse_enum(enums.WorkflowMode, data.get("mode")),
            verification_method=enums.parse_enum(
                enums.VerificationMethod, data.get("verificationMethod")
            ),
            message=get_str(data, "message"),
            redirect_url=get_str(data, "redirectUrl"),
            email_notifications=enums.parse_enum(
                enums.EmailNotificationPreference, data.get("emailNotifications")
            ),
            whatsapp_notifications=enums.parse_enum(
                enums.WhatsappNotificationPreference, data.get("whatsappNotifications")
            ),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "mode": enum_value(self.mode),
                "verificationMethod": enum_value(self.verification_method),
                "message": self.message,
                "redirectUrl": self.redirect_url,
                "emailNotifications": enum_value(self.email_notifications),
                "whatsappNotifications": enum_value(self.whatsapp_notifications),
            }
        )


# --------------------------------------------------------------------------- #
# Envelope create / read
# --------------------------------------------------------------------------- #
@dataclass
class CreateEnvelopeRequest:
    """Request body for creating an envelope (``POST /envelopes``).

    Attributes:
        file_name: The PDF file name, e.g. ``contract.pdf``. Required.
        title: Display title; defaults server-side to ``file_name``.
        recipients: Recipients to attach at creation time.
        workflow: Workflow configuration.
    """

    file_name: str
    title: Optional[str] = None
    recipients: Optional[List[RecipientInput]] = None
    workflow: Optional[WorkflowConfig] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CreateEnvelopeRequest":
        """Build a :class:`CreateEnvelopeRequest` from its JSON representation."""
        workflow = data.get("workflow")
        return cls(
            file_name=str(data["fileName"]),
            title=get_str(data, "title"),
            recipients=map_list(data, "recipients", RecipientInput.from_dict),
            workflow=(
                WorkflowConfig.from_dict(workflow)
                if isinstance(workflow, Mapping)
                else None
            ),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "fileName": self.file_name,
                "title": self.title,
                "recipients": serialize_list(self.recipients),
                "workflow": self.workflow.to_dict() if self.workflow else None,
            }
        )


@dataclass
class PresignedPostUpload:
    """A presigned S3 multipart POST target.

    To upload, POST ``multipart/form-data`` to :attr:`url`, appending every entry
    of :attr:`fields` **first, in order**, then the PDF as a part named ``file``
    **last**. Expect an HTTP 204 on success. Do not send the ``Authorization``
    header to S3.

    Attributes:
        url: The S3 endpoint to POST the form to.
        fields: Form fields that must be sent before the file part.
    """

    url: str
    fields: Dict[str, str]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PresignedPostUpload":
        """Build a :class:`PresignedPostUpload` from its JSON representation."""
        raw_fields = data.get("fields") or {}
        fields = {str(k): str(v) for k, v in dict(raw_fields).items()}
        return cls(url=str(data["url"]), fields=fields)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {"url": self.url, "fields": dict(self.fields)}


@dataclass
class CreateEnvelopeResponse:
    """Response from creating an envelope (``201``).

    Attributes:
        id: The new envelope's id.
        title: The envelope title.
        file_name: The PDF file name.
        status: Initial status, typically ``draft``.
        file_key: Storage key for the uploaded file.
        upload: Presigned upload target for the PDF.
        expires_in: Seconds until the upload URL expires.
        max_file_size: Maximum allowed upload size in bytes (10 MB).
        created_at: ISO-8601 creation timestamp.
        recipients_added: Number of recipients attached at creation.
    """

    id: str
    title: str
    file_name: str
    status: str
    file_key: str
    upload: PresignedPostUpload
    expires_in: int
    max_file_size: int
    created_at: str
    recipients_added: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CreateEnvelopeResponse":
        """Build a :class:`CreateEnvelopeResponse` from its JSON representation."""
        return cls(
            id=str(data["id"]),
            title=str(data.get("title", "")),
            file_name=str(data.get("fileName", "")),
            status=str(data.get("status", "")),
            file_key=str(data.get("fileKey", "")),
            upload=PresignedPostUpload.from_dict(data["upload"]),
            expires_in=int(data.get("expiresIn", 0)),
            max_file_size=int(data.get("maxFileSize", 0)),
            created_at=str(data.get("createdAt", "")),
            recipients_added=get_int(data, "recipientsAdded"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "id": self.id,
                "title": self.title,
                "fileName": self.file_name,
                "status": self.status,
                "fileKey": self.file_key,
                "upload": self.upload.to_dict(),
                "expiresIn": self.expires_in,
                "maxFileSize": self.max_file_size,
                "createdAt": self.created_at,
                "recipientsAdded": self.recipients_added,
            }
        )


@dataclass
class Envelope:
    """A single envelope (``GET /envelopes/{id}``).

    Attributes:
        id: The envelope id.
        title: The envelope title.
        status: The envelope's lifecycle status.
        file_key: Storage key for the uploaded file.
        created_at: ISO-8601 creation timestamp.
        updated_at: ISO-8601 last-update timestamp.
    """

    id: str
    title: str
    status: _EnvelopeStatusValue
    file_key: str
    created_at: str
    updated_at: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Envelope":
        """Build an :class:`Envelope` from its JSON representation."""
        status = enums.parse_enum(enums.EnvelopeStatus, data.get("status")) or ""
        return cls(
            id=str(data["id"]),
            title=str(data.get("title", "")),
            status=status,
            file_key=str(data.get("fileKey", "")),
            created_at=str(data.get("createdAt", "")),
            updated_at=str(data.get("updatedAt", "")),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "id": self.id,
            "title": self.title,
            "status": enum_value(self.status),
            "fileKey": self.file_key,
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
        }


@dataclass
class EnvelopeSummary:
    """A condensed envelope row returned by ``GET /envelopes`` (list).

    Attributes:
        id: The envelope id.
        title: The envelope title.
        status: The envelope's lifecycle status.
        created_at: ISO-8601 creation timestamp.
        updated_at: ISO-8601 last-update timestamp.
        total_recipients: Number of recipients on the envelope.
        completed_actions: Number of completed signing actions.
    """

    id: str
    title: str
    status: _EnvelopeStatusValue
    created_at: str
    updated_at: str
    total_recipients: Optional[int] = None
    completed_actions: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EnvelopeSummary":
        """Build an :class:`EnvelopeSummary` from its JSON representation."""
        status = enums.parse_enum(enums.EnvelopeStatus, data.get("status")) or ""
        return cls(
            id=str(data["id"]),
            title=str(data.get("title", "")),
            status=status,
            created_at=str(data.get("createdAt", "")),
            updated_at=str(data.get("updatedAt", "")),
            total_recipients=get_int(data, "totalRecipients"),
            completed_actions=get_int(data, "completedActions"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "id": self.id,
                "title": self.title,
                "status": enum_value(self.status),
                "createdAt": self.created_at,
                "updatedAt": self.updated_at,
                "totalRecipients": self.total_recipients,
                "completedActions": self.completed_actions,
            }
        )


@dataclass
class Recipient:
    """A recipient as returned by the API (response shape).

    Attributes:
        id: The recipient id.
        name: The recipient's display name.
        email: The recipient's email; empty string for phone-only recipients.
        phone: E.164 phone number, or ``None`` when not set.
        role: The recipient's role.
        order: Signing order.
        status: Per-recipient signing status.
        signature_method: The recipient's signing method.
        signature_methods: The methods the recipient can choose from, or
            ``None`` when not limited.
    """

    id: str
    name: str
    email: str
    phone: Optional[str]
    role: _RecipientRoleValue
    order: int
    status: _RecipientStatusValue
    signature_method: _SignatureMethodValue
    signature_methods: Optional[List[_SignatureMethodValue]] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Recipient":
        """Build a :class:`Recipient` from its JSON representation."""
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            email=str(data.get("email", "")),
            phone=get_str(data, "phone"),
            role=enums.parse_enum(enums.RecipientRole, data.get("role")) or "",
            order=int(data.get("order", 0)),
            status=enums.parse_enum(enums.RecipientStatus, data.get("status")) or "",
            signature_method=enums.parse_enum(
                enums.SignatureMethod, data.get("signatureMethod")
            )
            or "",
            signature_methods=_signature_methods(data),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        data = {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "role": enum_value(self.role),
            "order": self.order,
            "status": enum_value(self.status),
            "signatureMethod": enum_value(self.signature_method),
        }
        if self.signature_methods is not None:
            data["signatureMethods"] = _signature_method_values(self.signature_methods)
        return data


@dataclass
class AddRecipientsRequest:
    """Request body for ``POST /envelopes/{id}/recipients``.

    Attributes:
        recipients: The recipients to add. Required.
        replace_existing: Replace existing recipients instead of appending.
            Defaults to ``False`` (append).
    """

    recipients: List[RecipientInput]
    replace_existing: Optional[bool] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AddRecipientsRequest":
        """Build an :class:`AddRecipientsRequest` from its JSON representation."""
        return cls(
            recipients=map_list(data, "recipients", RecipientInput.from_dict) or [],
            replace_existing=get_bool(data, "replaceExisting"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "recipients": serialize_list(self.recipients),
                "replaceExisting": self.replace_existing,
            }
        )


# --------------------------------------------------------------------------- #
# Form fields
# --------------------------------------------------------------------------- #
@dataclass
class FieldValidationRules:
    """Validation constraints for a form field.

    Attributes:
        min: Minimum value for numeric fields.
        max: Maximum value for numeric fields.
        pattern: A regular expression the value must match.
        min_length: Minimum string length.
        max_length: Maximum string length (enforced by the PDF engine).
    """

    min: Optional[float] = None
    max: Optional[float] = None
    pattern: Optional[str] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FieldValidationRules":
        """Build a :class:`FieldValidationRules` from its JSON representation."""
        return cls(
            min=get_float(data, "min"),
            max=get_float(data, "max"),
            pattern=get_str(data, "pattern"),
            min_length=get_int(data, "minLength"),
            max_length=get_int(data, "maxLength"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "min": self.min,
                "max": self.max,
                "pattern": self.pattern,
                "minLength": self.min_length,
                "maxLength": self.max_length,
            }
        )


@dataclass
class RadioOption:
    """A single option within a radio group.

    Attributes:
        value: The option's value. Required.
        label: Display label; defaults to ``value``.
        page_number: 1-indexed page (MANUAL layout only).
        x: Horizontal position in points (MANUAL layout only).
        y: Vertical position in points (MANUAL layout only).
        width: Width in points (MANUAL layout only).
        height: Height in points (MANUAL layout only).
    """

    value: str
    label: Optional[str] = None
    page_number: Optional[int] = None
    x: Optional[float] = None
    y: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RadioOption":
        """Build a :class:`RadioOption` from its JSON representation."""
        return cls(
            value=str(data["value"]),
            label=get_str(data, "label"),
            page_number=get_int(data, "pageNumber"),
            x=get_float(data, "x"),
            y=get_float(data, "y"),
            width=get_float(data, "width"),
            height=get_float(data, "height"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "value": self.value,
                "label": self.label,
                "pageNumber": self.page_number,
                "x": self.x,
                "y": self.y,
                "width": self.width,
                "height": self.height,
            }
        )


@dataclass
class RadioGroupConfig:
    """Layout and options for a radio form field.

    Attributes:
        options: The radio options. Required.
        layout: ``AUTO`` (default) or ``MANUAL`` positioning.
        direction: Flow direction (AUTO layout only).
        spacing: Origin-to-origin stride between options, in points.
        radio_size: Radio glyph diameter in points.
        label_font_size: Font size for option labels.
    """

    options: List[RadioOption]
    layout: Optional[_RadioLayoutValue] = None
    direction: Optional[_RadioDirectionValue] = None
    spacing: Optional[float] = None
    radio_size: Optional[float] = None
    label_font_size: Optional[float] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RadioGroupConfig":
        """Build a :class:`RadioGroupConfig` from its JSON representation."""
        return cls(
            options=map_list(data, "options", RadioOption.from_dict) or [],
            layout=enums.parse_enum(enums.RadioLayout, data.get("layout")),
            direction=enums.parse_enum(enums.RadioDirection, data.get("direction")),
            spacing=get_float(data, "spacing"),
            radio_size=get_float(data, "radioSize"),
            label_font_size=get_float(data, "labelFontSize"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "options": serialize_list(self.options),
                "layout": enum_value(self.layout),
                "direction": enum_value(self.direction),
                "spacing": self.spacing,
                "radioSize": self.radio_size,
                "labelFontSize": self.label_font_size,
            }
        )


@dataclass
class FormFieldInput:
    """An interactive form field to place on a document (request shape).

    Attributes:
        type: The field type. Required.
        field_key: A key unique within the envelope. Required.
        page_number: 1-indexed page. Required.
        x: Points from the page's left edge (0.01 precision). Required.
        y: Points from the page's top edge (0.01 precision). Required.
        width: Field width in points. Required.
        height: Field height in points. Required.
        label: Field label; required for checkboxes when ``show_label`` is true.
        required: Whether the field must be filled. Defaults to ``False``.
        placeholder: Placeholder text.
        recipient_id: The recipient assigned to fill this field.
        default_value: Prefilled value (string, number, or boolean).
        multiline: Whether text/textarea fields wrap.
        show_label: Whether a checkbox shows its label.
        options: Choices for a dropdown field.
        radio_group: Configuration for a radio field.
        validation: Validation constraints.
        read_only: Whether the field is read-only. Defaults to ``False``.
        font_family: Font family for rendered text.
        font_weight: Font weight for rendered text.
        font_style: Font style for rendered text.
        font_size: Font size (6-72); auto-sized if omitted.
        text_color: Hex text color, e.g. ``#1a1a1a``.
        checkbox_size: Checkbox glyph size in points.
        checkbox_label_font_size: Checkbox label font size (8-24).
    """

    type: _FieldTypeValue
    field_key: str
    page_number: int
    x: float
    y: float
    width: float
    height: float
    label: Optional[str] = None
    required: Optional[bool] = None
    placeholder: Optional[str] = None
    recipient_id: Optional[str] = None
    default_value: Optional[Any] = None
    multiline: Optional[bool] = None
    show_label: Optional[bool] = None
    options: Optional[List[str]] = None
    radio_group: Optional[RadioGroupConfig] = None
    validation: Optional[FieldValidationRules] = None
    read_only: Optional[bool] = None
    font_family: Optional[_FontFamilyValue] = None
    font_weight: Optional[_FontWeightValue] = None
    font_style: Optional[_FontStyleValue] = None
    font_size: Optional[float] = None
    text_color: Optional[str] = None
    checkbox_size: Optional[float] = None
    checkbox_label_font_size: Optional[float] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FormFieldInput":
        """Build a :class:`FormFieldInput` from its JSON representation."""
        radio = data.get("radioGroup")
        validation = data.get("validation")
        options = data.get("options")
        return cls(
            type=enums.parse_enum(enums.FieldType, data.get("type")) or "",
            field_key=str(data.get("fieldKey", "")),
            page_number=int(data.get("pageNumber", 0)),
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
            width=float(data.get("width", 0.0)),
            height=float(data.get("height", 0.0)),
            label=get_str(data, "label"),
            required=get_bool(data, "required"),
            placeholder=get_str(data, "placeholder"),
            recipient_id=get_str(data, "recipientId"),
            default_value=data.get("defaultValue"),
            multiline=get_bool(data, "multiline"),
            show_label=get_bool(data, "showLabel"),
            options=[str(o) for o in options] if isinstance(options, list) else None,
            radio_group=(
                RadioGroupConfig.from_dict(radio) if isinstance(radio, Mapping) else None
            ),
            validation=(
                FieldValidationRules.from_dict(validation)
                if isinstance(validation, Mapping)
                else None
            ),
            read_only=get_bool(data, "readOnly"),
            font_family=enums.parse_enum(enums.FontFamily, data.get("fontFamily")),
            font_weight=enums.parse_enum(enums.FontWeight, data.get("fontWeight")),
            font_style=enums.parse_enum(enums.FontStyle, data.get("fontStyle")),
            font_size=get_float(data, "fontSize"),
            text_color=get_str(data, "textColor"),
            checkbox_size=get_float(data, "checkboxSize"),
            checkbox_label_font_size=get_float(data, "checkboxLabelFontSize"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "type": enum_value(self.type),
                "fieldKey": self.field_key,
                "pageNumber": self.page_number,
                "x": self.x,
                "y": self.y,
                "width": self.width,
                "height": self.height,
                "label": self.label,
                "required": self.required,
                "placeholder": self.placeholder,
                "recipientId": self.recipient_id,
                "defaultValue": self.default_value,
                "multiline": self.multiline,
                "showLabel": self.show_label,
                "options": self.options,
                "radioGroup": self.radio_group.to_dict() if self.radio_group else None,
                "validation": self.validation.to_dict() if self.validation else None,
                "readOnly": self.read_only,
                "fontFamily": enum_value(self.font_family),
                "fontWeight": enum_value(self.font_weight),
                "fontStyle": enum_value(self.font_style),
                "fontSize": self.font_size,
                "textColor": self.text_color,
                "checkboxSize": self.checkbox_size,
                "checkboxLabelFontSize": self.checkbox_label_font_size,
            }
        )


@dataclass
class FormField(FormFieldInput):
    """A form field as returned by the API: :class:`FormFieldInput` plus ``id``.

    Attributes:
        id: The server-assigned field id.
    """

    id: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FormField":
        """Build a :class:`FormField` from its JSON representation."""
        base = FormFieldInput.from_dict(data)
        return cls(
            id=str(data.get("id", "")),
            type=base.type,
            field_key=base.field_key,
            page_number=base.page_number,
            x=base.x,
            y=base.y,
            width=base.width,
            height=base.height,
            label=base.label,
            required=base.required,
            placeholder=base.placeholder,
            recipient_id=base.recipient_id,
            default_value=base.default_value,
            multiline=base.multiline,
            show_label=base.show_label,
            options=base.options,
            radio_group=base.radio_group,
            validation=base.validation,
            read_only=base.read_only,
            font_family=base.font_family,
            font_weight=base.font_weight,
            font_style=base.font_style,
            font_size=base.font_size,
            text_color=base.text_color,
            checkbox_size=base.checkbox_size,
            checkbox_label_font_size=base.checkbox_label_font_size,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, including ``id``."""
        out = super().to_dict()
        out["id"] = self.id
        return out


@dataclass
class SaveFieldsRequest:
    """Request body for ``POST /envelopes/{id}/fields``.

    Attributes:
        fields: The fields to save. Required.
        replace_existing: Replace existing fields instead of appending. Defaults
            to ``True`` (replace) — note this differs from recipients.
    """

    fields: List[FormFieldInput]
    replace_existing: Optional[bool] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SaveFieldsRequest":
        """Build a :class:`SaveFieldsRequest` from its JSON representation."""
        return cls(
            fields=map_list(data, "fields", FormFieldInput.from_dict) or [],
            replace_existing=get_bool(data, "replaceExisting"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "fields": serialize_list(self.fields),
                "replaceExisting": self.replace_existing,
            }
        )


@dataclass
class FilledValue:
    """A value a recipient filled into a form field.

    Attributes:
        id: The filled-value record id.
        field_id: The field this value belongs to.
        recipient_id: The recipient who provided the value.
        value: The filled value (untyped — string, number, or boolean).
        filled_at: ISO-8601 timestamp the value was recorded.
    """

    id: str
    field_id: str
    recipient_id: Optional[str]
    value: Any
    filled_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FilledValue":
        """Build a :class:`FilledValue` from its JSON representation."""
        return cls(
            id=str(data["id"]),
            field_id=str(data.get("fieldId", "")),
            recipient_id=get_str(data, "recipientId"),
            value=data.get("value"),
            filled_at=get_str(data, "filledAt"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "id": self.id,
            "fieldId": self.field_id,
            "recipientId": self.recipient_id,
            "value": self.value,
            "filledAt": self.filled_at,
        }


# --------------------------------------------------------------------------- #
# Send / status
# --------------------------------------------------------------------------- #
@dataclass
class SendEnvelopeRequest:
    """Request body for ``POST /envelopes/{id}/send``.

    The API defines an empty body; this model exists for symmetry and forward
    compatibility. It serializes to ``{}``.
    """

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SendEnvelopeRequest":
        """Build a :class:`SendEnvelopeRequest` (ignores any input keys)."""
        return cls()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to an empty JSON object."""
        return {}


@dataclass
class SendEnvelopeResponse:
    """Response from sending an envelope for signing.

    Attributes:
        message: A human-readable status message.
        envelope_id: The envelope that was sent.
        status: The resulting status, e.g. ``pending``.
        recipients: Per-recipient send details (raw objects, each with ``id``,
            ``name``, ``email``, ``role``, ``order``, ``status``, ``actionUrl``).
        workflow: The applied workflow settings (raw object).
    """

    message: str
    envelope_id: str
    status: str
    recipients: List[Dict[str, Any]] = field(default_factory=list)
    workflow: Optional[Dict[str, Any]] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SendEnvelopeResponse":
        """Build a :class:`SendEnvelopeResponse` from its JSON representation."""
        recipients = data.get("recipients")
        workflow = data.get("workflow")
        return cls(
            message=str(data.get("message", "")),
            envelope_id=str(data.get("envelopeId", "")),
            status=str(data.get("status", "")),
            recipients=(
                [dict(r) for r in recipients if isinstance(r, Mapping)]
                if isinstance(recipients, list)
                else []
            ),
            workflow=dict(workflow) if isinstance(workflow, Mapping) else None,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "message": self.message,
                "envelopeId": self.envelope_id,
                "status": self.status,
                "recipients": [dict(r) for r in self.recipients],
                "workflow": self.workflow,
            }
        )


@dataclass
class SigningProgress:
    """Signing progress for an envelope (``GET /envelopes/{id}/status``).

    Attributes:
        envelope_id: The envelope id.
        status: The envelope's lifecycle status.
        total_recipients: Total number of recipients.
        completed_count: Number of recipients who have completed their action.
        percentage: Completion percentage from 0 to 100.
        recipients: Per-recipient progress (raw objects, each with ``name``,
            ``email``, ``status``, ``signedAt``?, ``order``).
    """

    envelope_id: str
    status: _EnvelopeStatusValue
    total_recipients: int
    completed_count: int
    percentage: float
    recipients: List[Dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SigningProgress":
        """Build a :class:`SigningProgress` from its JSON representation."""
        recipients = data.get("recipients")
        status = enums.parse_enum(enums.EnvelopeStatus, data.get("status")) or ""
        return cls(
            envelope_id=str(data.get("envelopeId", "")),
            status=status,
            total_recipients=int(data.get("totalRecipients", 0)),
            completed_count=int(data.get("completedCount", 0)),
            percentage=float(data.get("percentage", 0.0)),
            recipients=(
                [dict(r) for r in recipients if isinstance(r, Mapping)]
                if isinstance(recipients, list)
                else []
            ),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "envelopeId": self.envelope_id,
            "status": enum_value(self.status),
            "totalRecipients": self.total_recipients,
            "completedCount": self.completed_count,
            "percentage": self.percentage,
            "recipients": [dict(r) for r in self.recipients],
        }


# --------------------------------------------------------------------------- #
# Templates
# --------------------------------------------------------------------------- #
@dataclass
class CreateTemplateRequest:
    """Request body for creating a template (``POST /templates``).

    Attributes:
        name: The template name. Required.
        file_name: The PDF file name, e.g. ``nda-template.pdf``. Required.
        description: An optional description.
        recipients: Recipient placeholders for the template.
        workflow: Default workflow configuration.
        form_fields: Template field dictionaries with ``id``, ``fieldKey`` and
            ``assignee``. Use API keys for all field and styling options.
    """

    name: str
    file_name: str
    description: Optional[str] = None
    recipients: Optional[List[RecipientInput]] = None
    workflow: Optional[WorkflowConfig] = None
    form_fields: Optional[List[Dict[str, Any]]] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CreateTemplateRequest":
        """Build a :class:`CreateTemplateRequest` from its JSON representation."""
        workflow = data.get("workflow")
        return cls(
            name=str(data["name"]),
            file_name=str(data["fileName"]),
            description=get_str(data, "description"),
            recipients=map_list(data, "recipients", RecipientInput.from_dict),
            workflow=(
                WorkflowConfig.from_dict(workflow)
                if isinstance(workflow, Mapping)
                else None
            ),
            form_fields=map_list(data, "formFields", dict),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "name": self.name,
                "fileName": self.file_name,
                "description": self.description,
                "recipients": serialize_list(self.recipients),
                "workflow": self.workflow.to_dict() if self.workflow else None,
                "formFields": self.form_fields,
            }
        )


@dataclass
class CreateTemplateResponse:
    """Response from creating a template (``201``).

    Attributes:
        id: The new template id.
        name: The template name.
        file_name: The PDF file name.
        file_key: Storage key for the uploaded file.
        upload: Presigned upload target for the PDF.
        expires_in: Seconds until the upload URL expires.
        max_file_size: Maximum allowed upload size in bytes.
        created_at: ISO-8601 creation timestamp.
        recipients_count: Number of recipient placeholders.
    """

    id: str
    name: str
    file_name: str
    file_key: str
    upload: PresignedPostUpload
    expires_in: int
    max_file_size: int
    created_at: str
    recipients_count: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CreateTemplateResponse":
        """Build a :class:`CreateTemplateResponse` from its JSON representation."""
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            file_name=str(data.get("fileName", "")),
            file_key=str(data.get("fileKey", "")),
            upload=PresignedPostUpload.from_dict(data["upload"]),
            expires_in=int(data.get("expiresIn", 0)),
            max_file_size=int(data.get("maxFileSize", 0)),
            created_at=str(data.get("createdAt", "")),
            recipients_count=get_int(data, "recipientsCount"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "id": self.id,
                "name": self.name,
                "fileName": self.file_name,
                "fileKey": self.file_key,
                "upload": self.upload.to_dict(),
                "expiresIn": self.expires_in,
                "maxFileSize": self.max_file_size,
                "createdAt": self.created_at,
                "recipientsCount": self.recipients_count,
            }
        )


@dataclass
class Template:
    """A single template (``GET /templates/{id}``).

    Attributes:
        id: The template id.
        name: The template name.
        description: The template description.
        file_name: The PDF file name.
        file_size: File size in bytes.
        status: Template lifecycle status.
        recipients: Recipient placeholders on the template.
        workflow: Default workflow configuration.
        usage_count: How many envelopes were created from this template.
        last_used_at: ISO-8601 timestamp of last use.
        created_at: ISO-8601 creation timestamp.
        updated_at: ISO-8601 last-update timestamp.
    """

    id: str
    name: str
    description: Optional[str]
    file_name: str
    file_size: Optional[int]
    status: _TemplateStatusValue
    recipients: List[Recipient] = field(default_factory=list)
    workflow: Optional[WorkflowConfig] = None
    usage_count: Optional[int] = None
    last_used_at: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""
    form_fields: List[Dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Template":
        """Build a :class:`Template` from its JSON representation."""
        workflow = data.get("workflow")
        status = enums.parse_enum(enums.TemplateStatus, data.get("status")) or ""
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            description=get_str(data, "description"),
            file_name=str(data.get("fileName", "")),
            file_size=get_int(data, "fileSize"),
            status=status,
            form_fields=map_list(data, "formFields", dict) or [],
            recipients=map_list(data, "recipients", Recipient.from_dict) or [],
            workflow=(
                WorkflowConfig.from_dict(workflow)
                if isinstance(workflow, Mapping)
                else None
            ),
            usage_count=get_int(data, "usageCount"),
            last_used_at=get_str(data, "lastUsedAt"),
            created_at=str(data.get("createdAt", "")),
            updated_at=str(data.get("updatedAt", "")),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "id": self.id,
                "name": self.name,
                "description": self.description,
                "fileName": self.file_name,
                "fileSize": self.file_size,
                "status": enum_value(self.status),
                "formFields": self.form_fields,
                "recipients": serialize_list(self.recipients),
                "workflow": self.workflow.to_dict() if self.workflow else None,
                "usageCount": self.usage_count,
                "lastUsedAt": self.last_used_at,
                "createdAt": self.created_at,
                "updatedAt": self.updated_at,
            }
        )


@dataclass
class TemplateSummary:
    """A condensed template row returned by ``GET /templates`` (list).

    Attributes:
        id: The template id.
        name: The template name.
        description: The template description.
        file_name: The PDF file name.
        status: Template lifecycle status.
        usage_count: How many envelopes were created from this template.
        recipients_count: Number of recipient placeholders.
        created_at: ISO-8601 creation timestamp.
        updated_at: ISO-8601 last-update timestamp.
    """

    id: str
    name: str
    description: Optional[str]
    file_name: str
    status: _TemplateStatusValue
    usage_count: Optional[int] = None
    recipients_count: Optional[int] = None
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TemplateSummary":
        """Build a :class:`TemplateSummary` from its JSON representation."""
        status = enums.parse_enum(enums.TemplateStatus, data.get("status")) or ""
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            description=get_str(data, "description"),
            file_name=str(data.get("fileName", "")),
            status=status,
            usage_count=get_int(data, "usageCount"),
            recipients_count=get_int(data, "recipientsCount"),
            created_at=str(data.get("createdAt", "")),
            updated_at=str(data.get("updatedAt", "")),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "id": self.id,
                "name": self.name,
                "description": self.description,
                "fileName": self.file_name,
                "status": enum_value(self.status),
                "usageCount": self.usage_count,
                "recipientsCount": self.recipients_count,
                "createdAt": self.created_at,
                "updatedAt": self.updated_at,
            }
        )


# --------------------------------------------------------------------------- #
# Credits
# --------------------------------------------------------------------------- #
@dataclass
class CreditTransaction:
    """A single entry in the credit ledger.

    Attributes:
        id: The transaction id.
        type: Whether credits were consumed, added, or refunded.
        amount: The signed credit amount.
        balance_after: The resulting balance after this transaction.
        reason: A short machine-ish reason code.
        description: A human-readable description.
        envelope_id: The related envelope, if any.
        signature_method: The signature method involved, if any.
        source: Origin of the transaction (API, dashboard, or billing).
        created_at: ISO-8601 creation timestamp.
    """

    id: str
    type: _CreditTypeValue
    amount: float
    balance_after: Optional[float] = None
    reason: Optional[str] = None
    description: Optional[str] = None
    envelope_id: Optional[str] = None
    signature_method: Optional[str] = None
    source: Optional[_CreditSourceValue] = None
    created_at: str = ""

    @property
    def document_id(self) -> Optional[str]:
        """Related document ID, also available through the legacy envelope_id."""
        return self.envelope_id

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CreditTransaction":
        """Build a :class:`CreditTransaction` from its JSON representation."""
        return cls(
            id=str(data["id"]),
            type=enums.parse_enum(enums.CreditTransactionType, data.get("type")) or "",
            amount=float(data.get("amount", 0.0)),
            balance_after=get_float(data, "balanceAfter"),
            reason=get_str(data, "reason"),
            description=get_str(data, "description"),
            envelope_id=get_str(data, "documentId") or get_str(data, "envelopeId"),
            signature_method=get_str(data, "signatureMethod"),
            source=enums.parse_enum(enums.CreditSource, data.get("source")),
            created_at=str(data.get("createdAt", "")),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "id": self.id,
                "type": enum_value(self.type),
                "amount": self.amount,
                "balanceAfter": self.balance_after,
                "reason": self.reason,
                "description": self.description,
                "documentId": self.document_id,
                "signatureMethod": self.signature_method,
                "source": enum_value(self.source),
                "createdAt": self.created_at,
            }
        )


@dataclass
class CreditBalance:
    """A credit balance, discriminated by :attr:`context`.

    The API returns one of three shapes. Rather than a brittle discriminated
    union, this SDK models a single struct with all fields optional plus a
    ``context`` accessor, per the SDK design contract's recommendation:

    * ``context="personal"`` — ``balance``, ``total_used``, ``total_added``.
    * ``context="organization"`` (owner/admin) — adds ``organization_id``,
      ``wallet_balance``.
    * ``context="workspace_member"`` — ``organization_id``, ``balance``,
      ``allocated_credits``, ``used_allocated_credits``, ``remaining_credits``.

    Attributes:
        context: personal, organization or workspace_member.
        balance: The available credit balance.
        total_used: Total credits ever used (personal / org owner).
        total_added: Total credits ever added (personal / org owner).
        organization_id: The organization id (organization contexts).
        wallet_balance: Org wallet balance (owner/admin only).
        allocated: Credits allocated to the member (member only).
        used: Credits used by the member (member only).
    """

    context: str
    balance: Optional[float] = None
    total_used: Optional[float] = None
    total_added: Optional[float] = None
    organization_id: Optional[str] = None
    wallet_balance: Optional[float] = None
    allocated: Optional[float] = None
    used: Optional[float] = None
    remaining_credits: Optional[float] = None

    @property
    def allocated_credits(self) -> Optional[float]:
        return self.allocated

    @property
    def used_allocated_credits(self) -> Optional[float]:
        return self.used

    @property
    def is_organization_member(self) -> bool:
        return self.context == "workspace_member" or (
            self.context == "organization" and self.allocated is not None
        )

    @property
    def is_personal(self) -> bool:
        """Whether this balance is for a personal (non-organization) context."""
        return self.context == "personal"

    @property
    def is_organization(self) -> bool:
        """Whether this balance is for an organization context."""
        return self.context in ("organization", "workspace_member")

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CreditBalance":
        """Build a :class:`CreditBalance` from its JSON representation."""
        return cls(
            context=str(data.get("context", "")),
            balance=get_float(data, "balance"),
            total_used=get_float(data, "totalUsed"),
            total_added=get_float(data, "totalAdded"),
            organization_id=get_str(data, "organizationId"),
            wallet_balance=get_float(data, "walletBalance"),
            allocated=get_float(data, "allocatedCredits" if "allocatedCredits" in data else "allocated"),
            used=get_float(data, "usedAllocatedCredits" if "usedAllocatedCredits" in data else "used"),
            remaining_credits=get_float(data, "remainingCredits"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting absent fields."""
        return drop_none(
            {
                "context": self.context,
                "balance": self.balance,
                "totalUsed": self.total_used,
                "totalAdded": self.total_added,
                "organizationId": self.organization_id,
                "walletBalance": self.wallet_balance,
                "allocatedCredits": self.allocated,
                "usedAllocatedCredits": self.used,
                "remainingCredits": self.remaining_credits,
            }
        )


@dataclass
class CreditUsage:
    """Aggregated credit usage over a date range (``GET /credits/usage``).

    Attributes:
        total_used: Total credits used in the period.
        start_date: Period start (ISO-8601), or None for empty usage.
        end_date: Period end (ISO-8601), or None for empty usage.
        breakdown: Usage broken down by category, e.g.
            ``{"document_signing": N, "aadhaar_esign": M}``.
    """

    total_used: float
    start_date: Optional[str]
    end_date: Optional[str]
    breakdown: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CreditUsage":
        """Build a :class:`CreditUsage` from its JSON representation."""
        period = data.get("period")
        period_map: Mapping[str, Any] = period if isinstance(period, Mapping) else {}
        breakdown = data.get("breakdown")
        return cls(
            total_used=float(data.get("totalUsed", 0.0)),
            start_date=get_str(period_map, "startDate"),
            end_date=get_str(period_map, "endDate"),
            breakdown=dict(breakdown) if isinstance(breakdown, Mapping) else {},
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "totalUsed": self.total_used,
            "period": {"startDate": self.start_date, "endDate": self.end_date},
            "breakdown": dict(self.breakdown),
        }


# --------------------------------------------------------------------------- #
# Health & API info
# --------------------------------------------------------------------------- #
@dataclass
class HealthStatus:
    """Result of the unauthenticated health check (``GET /health``).

    Attributes:
        status: The service status, e.g. ``"ok"``.
        timestamp: ISO-8601 timestamp the check ran.
        version: The API version string.
    """

    status: str
    timestamp: str
    version: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HealthStatus":
        """Build a :class:`HealthStatus` from its JSON representation."""
        return cls(
            status=str(data.get("status", "")),
            timestamp=str(data.get("timestamp", "")),
            version=str(data.get("version", "")),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "status": self.status,
            "timestamp": self.timestamp,
            "version": self.version,
        }


@dataclass
class ApiInfo:
    """API metadata returned by the root info endpoint (``GET /``).

    Attributes:
        name: The API's display name.
        version: The API version string.
        endpoints: A map of resource name to its base path, with keys
            ``envelopes``, ``credits``, ``templates``, ``workflows``, ``reports``, and ``estamping``.
        documentation: URL of the hosted API documentation.
    """

    name: str
    version: str
    endpoints: Dict[str, str] = field(default_factory=dict)
    documentation: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ApiInfo":
        """Build an :class:`ApiInfo` from its JSON representation."""
        raw = data.get("endpoints")
        endpoints = (
            {str(k): str(v) for k, v in dict(raw).items()}
            if isinstance(raw, Mapping)
            else {}
        )
        return cls(
            name=str(data.get("name", "")),
            version=str(data.get("version", "")),
            endpoints=endpoints,
            documentation=get_str(data, "documentation"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "name": self.name,
                "version": self.version,
                "endpoints": dict(self.endpoints),
                "documentation": self.documentation,
            }
        )


# --------------------------------------------------------------------------- #
# Envelope update / uploads / download / cancel
# --------------------------------------------------------------------------- #
@dataclass
class UpdateEnvelopeRequest:
    """Request body for ``PATCH /envelopes/{id}`` (``updateEnvelope``).

    Attributes:
        title: The new envelope title. Required.
    """

    title: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "UpdateEnvelopeRequest":
        """Build an :class:`UpdateEnvelopeRequest` from its JSON representation."""
        return cls(title=str(data["title"]))

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {"title": self.title}


@dataclass
class UpdateEnvelopeResponse:
    """Response from updating an envelope's title.

    Attributes:
        id: The envelope id.
        title: The updated title.
        updated_at: ISO-8601 last-update timestamp.
    """

    id: str
    title: str
    updated_at: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "UpdateEnvelopeResponse":
        """Build an :class:`UpdateEnvelopeResponse` from its JSON representation."""
        return cls(
            id=str(data["id"]),
            title=str(data.get("title", "")),
            updated_at=str(data.get("updatedAt", "")),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {"id": self.id, "title": self.title, "updatedAt": self.updated_at}


@dataclass
class GenerateUploadUrlResponse:
    """Response from minting a fresh presigned upload URL.

    Returned by ``POST /envelopes/{id}/uploads`` (``generateUploadUrl``) — use it
    to re-upload the PDF after the original upload URL expires.

    Attributes:
        upload: A fresh presigned S3 POST target.
        file_key: Storage key the file will be written to.
        expires_in: Seconds until the upload URL expires.
        max_file_size: Maximum allowed upload size in bytes.
    """

    upload: PresignedPostUpload
    file_key: str
    expires_in: int
    max_file_size: int

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "GenerateUploadUrlResponse":
        """Build a :class:`GenerateUploadUrlResponse` from its JSON representation."""
        return cls(
            upload=PresignedPostUpload.from_dict(data["upload"]),
            file_key=str(data.get("fileKey", "")),
            expires_in=int(data.get("expiresIn", 0)),
            max_file_size=int(data.get("maxFileSize", 0)),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "upload": self.upload.to_dict(),
            "fileKey": self.file_key,
            "expiresIn": self.expires_in,
            "maxFileSize": self.max_file_size,
        }


@dataclass
class DownloadUrl:
    """A presigned URL for downloading an envelope's PDF.

    Returned by ``GET /envelopes/{id}/file`` (``getDownloadUrl``).

    Attributes:
        url: The presigned download URL.
        expires_in: Seconds until the URL expires.
        file_name: The document's file name.
    """

    url: str
    expires_in: int
    file_name: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DownloadUrl":
        """Build a :class:`DownloadUrl` from its JSON representation."""
        return cls(
            url=str(data["url"]),
            expires_in=int(data.get("expiresIn", 0)),
            file_name=str(data.get("fileName", "")),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "url": self.url,
            "expiresIn": self.expires_in,
            "fileName": self.file_name,
        }


@dataclass
class CancelSigningResponse:
    """Response from cancelling a sent envelope (``POST /envelopes/{id}/cancel``).

    Attributes:
        message: A human-readable status message.
        envelope_id: The cancelled envelope's id.
        status: The resulting status, typically ``rejected``.
    """

    message: str
    envelope_id: str
    status: _EnvelopeStatusValue

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CancelSigningResponse":
        """Build a :class:`CancelSigningResponse` from its JSON representation."""
        status = enums.parse_enum(enums.EnvelopeStatus, data.get("status")) or ""
        return cls(
            message=str(data.get("message", "")),
            envelope_id=str(data.get("envelopeId", "")),
            status=status,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "message": self.message,
            "envelopeId": self.envelope_id,
            "status": enum_value(self.status),
        }


# --------------------------------------------------------------------------- #
# Recipients / fields action responses
# --------------------------------------------------------------------------- #
@dataclass
class AddRecipientsResponse:
    """Response from ``POST /envelopes/{id}/recipients`` (``addRecipients``).

    Attributes:
        message: A human-readable status message.
        recipients: The full recipient list after the add.
    """

    message: str
    recipients: List[Recipient] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AddRecipientsResponse":
        """Build an :class:`AddRecipientsResponse` from its JSON representation."""
        return cls(
            message=str(data.get("message", "")),
            recipients=map_list(data, "recipients", Recipient.from_dict) or [],
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "message": self.message,
            "recipients": serialize_list(self.recipients) or [],
        }


@dataclass
class SaveFieldsResponse:
    """Response from ``POST /envelopes/{id}/fields`` (``saveFormFields``).

    Attributes:
        message: A human-readable status message.
        fields: The full form-field list after the save.
        total: The total number of fields on the envelope.
    """

    message: str
    fields: List[FormField] = field(default_factory=list)
    total: int = 0

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SaveFieldsResponse":
        """Build a :class:`SaveFieldsResponse` from its JSON representation."""
        return cls(
            message=str(data.get("message", "")),
            fields=map_list(data, "fields", FormField.from_dict) or [],
            total=int(data.get("total", 0)),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "message": self.message,
            "fields": serialize_list(self.fields) or [],
            "total": self.total,
        }


@dataclass
class FormFieldList:
    """A non-paginated list of form fields with a flat count.

    Returned by ``GET /envelopes/{id}/fields`` (``listFormFields``). Unlike the
    paginated list endpoints, this carries ``total`` (a count) rather than a
    :class:`PageInfo`.

    Attributes:
        items: The form fields on the envelope.
        total: The total number of fields.
    """

    items: List[FormField] = field(default_factory=list)
    total: int = 0

    def __iter__(self) -> "Iterator[FormField]":
        """Iterate over the fields."""
        return iter(self.items)

    def __len__(self) -> int:
        """Return the number of fields."""
        return len(self.items)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FormFieldList":
        """Build a :class:`FormFieldList` from its JSON representation."""
        items = map_list(data, "items", FormField.from_dict) or []
        return cls(items=items, total=int(data.get("total", len(items))))

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {"items": serialize_list(self.items) or [], "total": self.total}


@dataclass
class FilledValueList:
    """A non-paginated list of filled field values with a flat count.

    Returned by ``GET /envelopes/{id}/fields/values`` (``getFilledValues``).

    Attributes:
        items: The values recipients filled into form fields.
        total: The total number of filled values.
    """

    items: List[FilledValue] = field(default_factory=list)
    total: int = 0

    def __iter__(self) -> "Iterator[FilledValue]":
        """Iterate over the filled values."""
        return iter(self.items)

    def __len__(self) -> int:
        """Return the number of filled values."""
        return len(self.items)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FilledValueList":
        """Build a :class:`FilledValueList` from its JSON representation."""
        items = map_list(data, "items", FilledValue.from_dict) or []
        return cls(items=items, total=int(data.get("total", len(items))))

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {"items": serialize_list(self.items) or [], "total": self.total}


@dataclass
class SendReminderResponse:
    """Response from sending a signing reminder to a recipient.

    Returned by ``POST /envelopes/{id}/recipients/{recipientId}/reminders``.

    Attributes:
        message: A human-readable status message.
        recipient_id: The recipient who was reminded.
        recipient_email: The email the reminder was sent to.
        reminders_sent: Total email reminders queued for this recipient.
        recipient_phone: The recipient's phone if available.
        deliveries: Channel and queue status per attempted delivery.
        resend_available_at: Earliest timestamp for another reminder.
    """

    message: str
    recipient_id: str
    recipient_email: Optional[str] = None
    reminders_sent: Optional[int] = None
    recipient_phone: Optional[str] = None
    deliveries: List[Dict[str, str]] = field(default_factory=list)
    resend_available_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SendReminderResponse":
        """Build a :class:`SendReminderResponse` from its JSON representation."""
        return cls(
            message=str(data.get("message", "")),
            recipient_id=str(data.get("recipientId", "")),
            recipient_email=get_str(data, "recipientEmail"),
            reminders_sent=get_int(data, "remindersSent"),
            recipient_phone=get_str(data, "recipientPhone"),
            deliveries=map_list(data, "deliveries", dict) or [],
            resend_available_at=get_str(data, "resendAvailableAt"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "message": self.message,
                "recipientId": self.recipient_id,
                "recipientEmail": self.recipient_email,
                "remindersSent": self.reminders_sent,
                "recipientPhone": self.recipient_phone,
                "deliveries": self.deliveries,
                "resendAvailableAt": self.resend_available_at,
            }
        )


# --------------------------------------------------------------------------- #
# Template update / from-template / duplicate
# --------------------------------------------------------------------------- #
@dataclass
class UpdateTemplateRequest:
    """Request body for ``PATCH /templates/{id}`` (``updateTemplate``).

    All fields are optional; send only what you want to change.

    Attributes:
        name: A new template name.
        description: A new description.
        workflow: A replacement default workflow configuration.
    """

    name: Optional[str] = None
    description: Optional[str] = None
    workflow: Optional[WorkflowConfig] = None
    recipients: Optional[List[RecipientInput]] = None
    form_fields: Optional[List[Dict[str, Any]]] = None
    status: Optional[_TemplateStatusValue] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "UpdateTemplateRequest":
        """Build an :class:`UpdateTemplateRequest` from its JSON representation."""
        workflow = data.get("workflow")
        return cls(
            name=get_str(data, "name"),
            recipients=map_list(data, "recipients", RecipientInput.from_dict),
            form_fields=map_list(data, "formFields", dict),
            status=enums.parse_enum(enums.TemplateStatus, data.get("status")),
            description=get_str(data, "description"),
            workflow=(
                WorkflowConfig.from_dict(workflow)
                if isinstance(workflow, Mapping)
                else None
            ),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "name": self.name,
                "recipients": serialize_list(self.recipients),
                "formFields": self.form_fields,
                "status": enum_value(self.status),
                "description": self.description,
                "workflow": self.workflow.to_dict() if self.workflow else None,
            }
        )


@dataclass
class UpdateTemplateResponse:
    """Response from updating a template.

    Attributes:
        id: The template id.
        name: The template name after the update.
        description: The template description after the update.
        recipients_count: Number of recipient placeholders.
        updated_at: ISO-8601 last-update timestamp.
    """

    id: str
    name: str
    description: Optional[str]
    recipients_count: Optional[int] = None
    updated_at: str = ""
    status: Optional[_TemplateStatusValue] = None
    form_fields_count: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "UpdateTemplateResponse":
        """Build an :class:`UpdateTemplateResponse` from its JSON representation."""
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            description=get_str(data, "description"),
            recipients_count=get_int(data, "recipientsCount"),
            updated_at=str(data.get("updatedAt", "")),
            status=enums.parse_enum(enums.TemplateStatus, data.get("status")),
            form_fields_count=get_int(data, "formFieldsCount"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return drop_none(
            {
                "id": self.id,
                "name": self.name,
                "description": self.description,
                "recipientsCount": self.recipients_count,
                "updatedAt": self.updated_at,
                "status": enum_value(self.status),
                "formFieldsCount": self.form_fields_count,
            }
        )


@dataclass
class RecipientMappingEntry:
    """Maps a template recipient placeholder to a concrete recipient.

    Used in :class:`CreateEnvelopeFromTemplateRequest`.

    Attributes:
        template_recipient_id: The placeholder recipient id on the template.
            Required.
        name: The concrete recipient's display name. Required.
        email: The concrete recipient's email.
        phone: The concrete recipient's E.164 phone number.
    """

    template_recipient_id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RecipientMappingEntry":
        """Build a :class:`RecipientMappingEntry` from its JSON representation."""
        return cls(
            template_recipient_id=str(data["templateRecipientId"]),
            name=str(data["name"]),
            email=get_str(data, "email"),
            phone=get_str(data, "phone"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "templateRecipientId": self.template_recipient_id,
                "name": self.name,
                "email": self.email,
                "phone": self.phone,
            }
        )


@dataclass
class TemplatePrefillValue:
    """An explicit value for a sender-owned field on a template."""

    field_id: str
    field_key: str
    value: Union[str, bool, int, float, List[str]]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TemplatePrefillValue":
        return cls(field_id=data["fieldId"], field_key=data["fieldKey"], value=data["value"])

    def to_dict(self) -> Dict[str, Any]:
        return {"fieldId": self.field_id, "fieldKey": self.field_key, "value": self.value}


@dataclass
class CreateEnvelopeFromTemplateRequest:
    """Request body for ``POST /templates/{id}/documents``.

    Attributes:
        title: The new envelope's title. Required.
        recipient_mapping: Maps each template recipient placeholder to a concrete
            recipient. Required.
        workflow: An optional workflow override for the created envelope.
        prefill_values: Sender-owned field values keyed by field ID and field key.
    """

    title: str
    recipient_mapping: List[RecipientMappingEntry]
    workflow: Optional[WorkflowConfig] = None
    prefill_values: Optional[List[TemplatePrefillValue]] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CreateEnvelopeFromTemplateRequest":
        """Build the request from its JSON representation."""
        workflow = data.get("workflow")
        return cls(
            title=str(data["title"]),
            prefill_values=map_list(data, "prefillValues", TemplatePrefillValue.from_dict),
            recipient_mapping=(
                map_list(data, "recipientMapping", RecipientMappingEntry.from_dict)
                or []
            ),
            workflow=(
                WorkflowConfig.from_dict(workflow)
                if isinstance(workflow, Mapping)
                else None
            ),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none(
            {
                "title": self.title,
                "prefillValues": serialize_list(self.prefill_values),
                "recipientMapping": serialize_list(self.recipient_mapping) or [],
                "workflow": self.workflow.to_dict() if self.workflow else None,
            }
        )


@dataclass
class CreateEnvelopeFromTemplateResponse:
    """Response from creating an envelope from a template (``201``).

    Attributes:
        envelope_id: The new envelope's id.
        message: A human-readable status message.
        status: The new envelope's status, typically ``draft``.
    """

    envelope_id: str
    message: str
    status: _EnvelopeStatusValue

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CreateEnvelopeFromTemplateResponse":
        """Build the response from its JSON representation."""
        status = enums.parse_enum(enums.EnvelopeStatus, data.get("status")) or ""
        return cls(
            envelope_id=str(data.get("envelopeId", "")),
            message=str(data.get("message", "")),
            status=status,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {
            "envelopeId": self.envelope_id,
            "message": self.message,
            "status": enum_value(self.status),
        }


@dataclass
class DuplicateTemplateRequest:
    """Request body for ``POST /templates/{id}/copies`` (``duplicateTemplate``).

    Attributes:
        new_name: Optional name for the copy; defaults server-side.
    """

    new_name: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DuplicateTemplateRequest":
        """Build a :class:`DuplicateTemplateRequest` from its JSON representation."""
        return cls(new_name=get_str(data, "newName"))

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape, omitting unset fields."""
        return drop_none({"newName": self.new_name})


@dataclass
class DuplicateTemplateResponse:
    """Response from duplicating a template (``201``).

    Attributes:
        id: The new (copied) template's id.
        name: The copy's name.
        created_at: ISO-8601 creation timestamp.
    """

    id: str
    name: str
    created_at: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DuplicateTemplateResponse":
        """Build a :class:`DuplicateTemplateResponse` from its JSON representation."""
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            created_at=str(data.get("createdAt", "")),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to the exact camelCase JSON shape."""
        return {"id": self.id, "name": self.name, "createdAt": self.created_at}
