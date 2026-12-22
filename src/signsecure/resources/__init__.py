"""Resource clients for the SignSecure API.

Each resource groups a set of related API operations and drives them through the
shared :class:`~signsecure.transport.Transport`. Resource clients never touch
HTTP, retries, or error parsing directly — that all lives in the transport.

The resources are attached to :class:`~signsecure.client.SignSecureClient`
as the ``health``, ``envelopes``, ``recipients``, ``form_fields``, ``templates``,
``credits`` and ``workflows`` accessors.
"""

from __future__ import annotations

from .base import Resource
from .credits import CreditsResource
from .envelopes import EnvelopesResource
from .form_fields import FormFieldsResource
from .health import HealthResource
from .recipients import RecipientsResource
from .templates import TemplatesResource
from .workflows import WorkflowsResource

__all__ = [
    "Resource",
    "HealthResource",
    "EnvelopesResource",
    "RecipientsResource",
    "FormFieldsResource",
    "TemplatesResource",
    "CreditsResource",
    "WorkflowsResource",
]
