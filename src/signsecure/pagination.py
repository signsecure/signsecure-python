"""Pagination primitives shared by every list endpoint.

List endpoints return a :class:`Page` — the ``items`` for the requested page
plus the :class:`~signsecure.models.PageInfo` metadata. When you want to walk
every page transparently, use :meth:`Page.auto_paging_iter`, which re-issues the
same request (same filters and ``limit``) advancing ``page`` while
``pageInfo.hasNext`` is true.

Resource clients construct pages via :func:`Page.from_response`, passing
a ``fetch_page`` callback that maps a 1-indexed page number to the next
:class:`Page`. This keeps auto-paging logic in one place.
"""

from __future__ import annotations

from typing import Any, Callable, Generic, Iterator, List, Mapping, Optional, TypeVar

from .models import PageInfo

__all__ = ["Page"]

_T = TypeVar("_T")

#: A callback that fetches page ``n`` (1-indexed) and returns it as a ``Page``.
FetchPage = Callable[[int], "Page[_T]"]


class Page(Generic[_T]):
    """One page of a paginated list, plus a transparent all-pages iterator.

    Attributes:
        items: The items on this page, already deserialized to model instances.
        page_info: Pagination metadata for this page.
    """

    def __init__(
        self,
        items: List[_T],
        page_info: PageInfo,
        *,
        fetch_page: Optional["FetchPage[_T]"] = None,
    ) -> None:
        """Initialize a page.

        Args:
            items: The deserialized items for this page.
            page_info: Pagination metadata.
            fetch_page: Optional callback to fetch a later page by number,
                enabling :meth:`auto_paging_iter`. When ``None``, auto-paging
                yields only this page's items.
        """
        self.items = items
        self.page_info = page_info
        self._fetch_page = fetch_page

    @classmethod
    def from_response(
        cls,
        data: Mapping[str, Any],
        item_factory: Callable[[Mapping[str, Any]], _T],
        *,
        fetch_page: Optional["FetchPage[_T]"] = None,
    ) -> "Page[_T]":
        """Build a :class:`Page` from a ``{ items, pageInfo }`` response body.

        Args:
            data: The raw JSON body containing ``items`` and ``pageInfo``.
            item_factory: A callable turning each raw item dict into a model.
            fetch_page: Optional callback used by :meth:`auto_paging_iter` to
                fetch subsequent pages.

        Returns:
            A populated :class:`Page`.
        """
        raw_items = data.get("items")
        items: List[_T] = (
            [item_factory(item) for item in raw_items if isinstance(item, Mapping)]
            if isinstance(raw_items, list)
            else []
        )
        page_info = PageInfo.from_dict(dict(data.get("pageInfo", {})))
        return cls(items, page_info, fetch_page=fetch_page)

    def __iter__(self) -> Iterator[_T]:
        """Iterate over the items on *this page only*."""
        return iter(self.items)

    def __len__(self) -> int:
        """Return the number of items on this page."""
        return len(self.items)

    @property
    def has_next(self) -> bool:
        """Whether a page after this one exists."""
        return self.page_info.has_next

    def auto_paging_iter(self) -> Iterator[_T]:
        """Yield every item across all pages, fetching later pages on demand.

        Starts from this page's items, then — while ``pageInfo.hasNext`` is true
        and a ``fetch_page`` callback is available — fetches ``page + 1`` with
        the same filters and ``limit`` and continues yielding. Exceptions raised
        while fetching a later page propagate to the caller (they are not
        swallowed).

        Yields:
            Each item, in order, across every page.
        """
        current: "Page[_T]" = self
        while True:
            for item in current.items:
                yield item
            if not current.page_info.has_next or current._fetch_page is None:
                return
            current = current._fetch_page(current.page_info.page + 1)
