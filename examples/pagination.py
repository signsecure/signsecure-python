"""Demonstrate the ``Page`` wrapper and its transparent auto-pager.

In real code you get a ``Page`` back from ``client.envelopes.list(...)`` and
iterate it::

    page = client.envelopes.list(limit=50)
    for env in page.items:            # this page only
        print(env.id, env.status)
    for env in client.envelopes.list().auto_paging_iter():  # every page
        print(env.id)

To keep this example runnable offline, the ``main()`` below builds ``Page``
objects from canned response payloads (no network needed) to show exactly how
``page.items``, ``page.page_info``, and ``page.auto_paging_iter()`` behave — the
same objects ``list(...)`` returns.

Run:
    python examples/pagination.py
"""

from __future__ import annotations

from typing import Any, Dict

from signsecure import EnvelopeSummary
from signsecure.pagination import Page

# Two canned pages, keyed by page number, as the API would return them.
_RESPONSES: Dict[int, Dict[str, Any]] = {
    1: {
        "items": [
            {"id": "env_1", "title": "A", "status": "pending", "createdAt": "", "updatedAt": ""},
            {"id": "env_2", "title": "B", "status": "draft", "createdAt": "", "updatedAt": ""},
        ],
        "pageInfo": {
            "page": 1, "limit": 2, "total": 3, "totalPages": 2,
            "hasNext": True, "hasPrevious": False,
        },
    },
    2: {
        "items": [
            {"id": "env_3", "title": "C", "status": "completed", "createdAt": "", "updatedAt": ""},
        ],
        "pageInfo": {
            "page": 2, "limit": 2, "total": 3, "totalPages": 2,
            "hasNext": False, "hasPrevious": True,
        },
    },
}


def fetch_page(page_number: int) -> "Page[EnvelopeSummary]":
    """Build a ``Page`` for the given page number (stands in for an API call)."""
    return Page.from_response(
        _RESPONSES[page_number], EnvelopeSummary.from_dict, fetch_page=fetch_page
    )


def main() -> None:
    first = fetch_page(1)

    print("First page only:")
    for env in first.items:
        print(" ", env.id, env.status)
    print("  page_info:", first.page_info.to_dict())

    print("\nAll pages via auto_paging_iter():")
    for env in first.auto_paging_iter():
        print(" ", env.id, env.status)


if __name__ == "__main__":
    main()
