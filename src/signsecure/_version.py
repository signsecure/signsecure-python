"""Version metadata for the SignSecure SDK.

This module is the single source of truth for the SDK's semantic version and
the ``langId`` token embedded in the ``User-Agent`` header.
"""

from __future__ import annotations

#: The public semantic version of this SDK. Kept in sync with ``pyproject.toml``.
VERSION: str = "1.0.0"

#: The fixed language identifier used in the ``User-Agent`` header. This value
#: never changes with the Python runtime.
LANG_ID: str = "python"

#: The default ``User-Agent`` header value sent on every request, e.g.
#: ``signsecure-python/1.0.0``.
USER_AGENT: str = f"signsecure-{LANG_ID}/{VERSION}"
