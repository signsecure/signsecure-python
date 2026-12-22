"""Validation and encoding helpers for URL path segments."""

from __future__ import annotations

import urllib.parse


def encode_path_segment(value: str, name: str = "id") -> str:
    """Validate and percent-encode one untrusted URL path segment."""
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    if not value.strip():
        raise ValueError(f"{name} must not be empty or whitespace-only")
    if value in {".", ".."}:
        raise ValueError(f"{name} must not be a dot path segment")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"{name} must not contain control characters")
    return urllib.parse.quote(value, safe="")
