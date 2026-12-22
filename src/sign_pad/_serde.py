"""Internal (de)serialization helpers shared by all models.

These utilities keep the model layer terse while guaranteeing that wire JSON is
always camelCase and matches the OpenAPI spec exactly, even though Python member
names are ``snake_case``. Nothing here is part of the public API.
"""

from __future__ import annotations

import enum
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, TypeVar

_T = TypeVar("_T")


def enum_value(value: Any) -> Any:
    """Return the wire form of a value that may be a str-valued enum.

    Enum members serialize to their ``.value``; plain strings (used for
    forward-compatible unknown enum values) and all other values pass through
    unchanged.
    """
    if isinstance(value, enum.Enum):
        return value.value
    return value


def drop_none(data: Dict[str, Any]) -> Dict[str, Any]:
    """Return ``data`` without keys whose value is ``None``.

    Optional request fields are omitted from the wire body entirely rather than
    sent as ``null``, matching the API's "absent means default" semantics.
    """
    return {key: value for key, value in data.items() if value is not None}


def get_str(data: Mapping[str, Any], key: str) -> Optional[str]:
    """Read ``key`` from ``data`` as an optional string."""
    value = data.get(key)
    return None if value is None else str(value)


def get_int(data: Mapping[str, Any], key: str) -> Optional[int]:
    """Read ``key`` from ``data`` as an optional int."""
    value = data.get(key)
    return None if value is None else int(value)


def get_float(data: Mapping[str, Any], key: str) -> Optional[float]:
    """Read ``key`` from ``data`` as an optional float."""
    value = data.get(key)
    return None if value is None else float(value)


def get_bool(data: Mapping[str, Any], key: str) -> Optional[bool]:
    """Read ``key`` from ``data`` as an optional bool."""
    value = data.get(key)
    return None if value is None else bool(value)


def map_list(
    data: Mapping[str, Any],
    key: str,
    factory: Callable[[Mapping[str, Any]], _T],
) -> Optional[List[_T]]:
    """Deserialize ``data[key]`` (a JSON array of objects) via ``factory``.

    Returns ``None`` when the key is absent or ``null``.
    """
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, Sequence):
        return None
    return [factory(item) for item in value if isinstance(item, Mapping)]


def serialize_list(items: Optional[Sequence[Any]]) -> Optional[List[Any]]:
    """Serialize a list of models (each exposing ``to_dict``) or ``None``."""
    if items is None:
        return None
    return [item.to_dict() for item in items]
