"""String-valued enumerations for the SignSecure API.

Every enum is a :class:`str` subclass of :class:`enum.Enum`, so values serialize
to their exact wire string and compare equal to that string. Deserialization is
**forward-compatible**: unrecognized values do not raise. Use :func:`parse_enum`
(or a model's ``from_dict``) to coerce a wire value to an enum member, falling
back to the raw string when the value is not (yet) known to this SDK version.
"""

from __future__ import annotations

import enum
from typing import Optional, Type, TypeVar, Union

__all__ = [
    "EnvelopeStatus",
    "RecipientRole",
    "SignatureMethod",
    "VerificationMethod",
    "WorkflowMode",
    "EmailNotificationPreference",
    "WhatsappNotificationPreference",
    "FieldType",
    "RecipientStatus",
    "TemplateStatus",
    "CreditTransactionType",
    "CreditSource",
    "FontFamily",
    "FontWeight",
    "FontStyle",
    "RadioLayout",
    "RadioDirection",
    "TextPlacementPosition",
    "parse_enum",
]

_E = TypeVar("_E", bound=enum.Enum)


class EnvelopeStatus(str, enum.Enum):
    """Lifecycle status of an envelope."""

    DRAFT = "draft"
    ESTAMPING = "estamping"
    PENDING = "pending"
    COMPLETED = "completed"
    REJECTED = "rejected"
    EXPIRED = "expired"
    FAILED = "failed"


class RecipientRole(str, enum.Enum):
    """The role a recipient plays in the signing workflow."""

    SIGNER = "signer"
    APPROVER = "approver"
    CC = "cc"


class SignatureMethod(str, enum.Enum):
    """The signing method available to (or required of) a recipient."""

    ELECTRONIC = "electronic"
    DSC_USB = "dsc_usb"
    AADHAAR_OTP = "aadhaar_otp"
    AADHAAR_BIOMETRIC = "aadhaar_biometric"
    ALL = "all"


class VerificationMethod(str, enum.Enum):
    """How a recipient's identity is verified before signing."""

    LINK_ONLY = "link_only"
    EMAIL_VERIFICATION = "email_verification"
    WHATSAPP_VERIFICATION = "whatsapp_verification"
    EMAIL_OR_WHATSAPP_VERIFICATION = "email_or_whatsapp_verification"


class WorkflowMode(str, enum.Enum):
    """Whether recipients sign one after another or all at once."""

    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"


class EmailNotificationPreference(str, enum.Enum):
    """Which signing events trigger email notifications. Defaults to ``ALL``."""

    ALL = "all"
    COMPLETION_ONLY = "completion_only"
    NONE = "none"


class WhatsappNotificationPreference(str, enum.Enum):
    """Which signing events trigger WhatsApp notifications. Defaults to ``NONE``."""

    ALL = "all"
    COMPLETION_ONLY = "completion_only"
    NONE = "none"


class FieldType(str, enum.Enum):
    """The type of an interactive form field placed on a document."""

    TEXT = "text"
    TEXTAREA = "textarea"
    EMAIL = "email"
    NUMBER = "number"
    DATE = "date"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    DROPDOWN = "dropdown"
    SIGNATURE = "signature"
    IMAGE = "image"
    STAMP = "stamp"


class RecipientStatus(str, enum.Enum):
    """Per-recipient signing status."""

    PENDING = "pending"
    SIGNED = "signed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class TemplateStatus(str, enum.Enum):
    """Lifecycle status of a template."""

    ACTIVE = "active"
    ARCHIVED = "archived"


class CreditTransactionType(str, enum.Enum):
    """The kind of a credit-ledger transaction."""

    CONSUME = "consume"
    ADD = "add"
    REFUND = "refund"


class CreditSource(str, enum.Enum):
    """The origin of a credit transaction."""

    API = "api"
    BILLING = "billing"
    DASHBOARD = "dashboard"


class FontFamily(str, enum.Enum):
    """Font family for text rendered into a form field."""

    SANS_SERIF = "sans-serif"
    SERIF = "serif"
    MONOSPACE = "monospace"


class FontWeight(str, enum.Enum):
    """Font weight for text rendered into a form field."""

    NORMAL = "normal"
    BOLD = "bold"


class FontStyle(str, enum.Enum):
    """Font style for text rendered into a form field."""

    NORMAL = "normal"
    ITALIC = "italic"


class RadioLayout(str, enum.Enum):
    """How a radio group is laid out on the page."""

    AUTO = "AUTO"
    MANUAL = "MANUAL"


class RadioDirection(str, enum.Enum):
    """Direction radio options flow when ``layout`` is ``AUTO``."""

    VERTICAL = "VERTICAL"
    HORIZONTAL = "HORIZONTAL"


class TextPlacementPosition(str, enum.Enum):
    """Where a signature is placed relative to matched text."""

    ABOVE = "above"
    BELOW = "below"


def parse_enum(enum_cls: Type[_E], value: Optional[object]) -> Optional[Union[_E, str]]:
    """Coerce a wire value into an enum member, tolerating unknown values.

    This implements the SDK's forward-compatible unknown-enum policy: if the
    server returns a value this SDK version does not recognize, the raw string
    is returned unchanged instead of raising, so newly added server enum values
    never crash deserialization.

    Args:
        enum_cls: The target enum class.
        value: The raw wire value (typically a string), or ``None``.

    Returns:
        The matching enum member, or the raw ``str`` for an unknown value, or
        ``None`` when ``value`` is ``None``.
    """
    if value is None:
        return None
    if isinstance(value, enum_cls):
        return value
    try:
        return enum_cls(value)
    except ValueError:
        return str(value)
