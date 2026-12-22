"""Shared base class for resource clients.

A :class:`Resource` holds a reference to the shared
:class:`~signsecure.transport.Transport` and a small helper for reading raw PDF
bytes from the various file inputs that ``create_and_upload`` accepts.
"""

from __future__ import annotations

import os
from typing import IO, Union

from ..transport import Transport

__all__ = ["Resource", "FileInput"]

#: The idiomatic file inputs ``create_and_upload`` helpers accept: a filesystem
#: path, raw ``bytes``, or an open binary stream.
FileInput = Union[str, "os.PathLike[str]", bytes, bytearray, IO[bytes]]


class Resource:
    """Base class holding the shared transport used to issue requests."""

    def __init__(self, transport: Transport) -> None:
        """Initialize the resource.

        Args:
            transport: The shared transport from the owning client.
        """
        self._transport = transport

    @staticmethod
    def _read_file_bytes(file: FileInput) -> bytes:
        """Read a file input into raw bytes.

        Args:
            file: A filesystem path, raw ``bytes``/``bytearray``, or an open
                binary stream (anything with a ``read`` method).

        Returns:
            The file's contents as ``bytes``.

        Raises:
            OSError: If a path cannot be opened or read.
            TypeError: If ``file`` is not a supported input type.
        """
        if isinstance(file, (bytes, bytearray)):
            return bytes(file)
        if isinstance(file, (str, os.PathLike)):
            with open(file, "rb") as handle:
                return handle.read()
        read = getattr(file, "read", None)
        if callable(read):
            data = read()
            if isinstance(data, (bytes, bytearray)):
                return bytes(data)
            raise TypeError("File stream 'read' must return bytes.")
        raise TypeError(
            "Unsupported file input: expected a path, bytes, or a binary stream."
        )
