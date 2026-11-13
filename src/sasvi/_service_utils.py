# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared helpers for binding generated payloads into handwritten wrappers.

Extracts collection items from generated payloads, applies wrapper factories,
converts models into plain Python data, and filters ``UNSET`` sentinels out of
keyword arguments before calling raw generated service operations.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any, Generic, Literal, NoReturn, TypeVar, cast

from ._generated.datahub.types import UNSET
from .errors import IncompleteListingError
from .handles import raw_get, raw_to_python

logger = logging.getLogger("sasvi")

BoundT = TypeVar("BoundT")
PageItemT = TypeVar("PageItemT")

# Default ceiling on the number of pages a single exhaustive listing may
# fetch when the caller places no ``max_items`` bound. Chosen large enough that
# real collections page freely, but finite so a non-advancing server cannot spin
# forever.
_DEFAULT_PAGE_CAP = 10_000


@dataclass(frozen=True)
class Page(Generic[PageItemT]):
    """One page of a listing, with whatever the server said about the whole.

    A page callable that returns only its items throws away the server's own
    count, which leaves the paginator guessing from the page size. A short page
    is not proof of exhaustion.

    Attributes:
        items: The items this page yielded to the caller.
        total: The server-reported size of the whole collection, when it sent
            one.
        consumed: Rows the server actually returned, when the callable filtered
            some out before returning them. Offsets advance by this, not by the
            number of items handed back.
    """

    # A listing that stopped at a short page returned a partial result as if it were whole.

    items: list[PageItemT]
    total: int | None = None
    consumed: int | None = None

    @property
    def raw_length(self) -> int:
        """Rows the server returned for this page."""
        return len(self.items) if self.consumed is None else self.consumed

    def map(self, binder: Callable[[PageItemT], BoundT]) -> Page[BoundT]:
        """Return this page with every item passed through ``binder``.

        Lets a wrapper layer re-bind a page without losing the envelope the
        layer below it read from the server.

        Args:
            binder: Factory applied to each item.

        Returns:
            A page of bound items carrying this page's total and row count.
        """
        # Re-binding a page dropped the server's count.
        return Page(
            items=[binder(item) for item in self.items],
            total=self.total,
            consumed=self.raw_length,
        )


def server_count(result: object) -> int | None:
    """Return a collection payload's server-reported total, or ``None``.

    Args:
        result: Generated collection payload.

    Returns:
        The count when the server sent a usable one.
    """
    count = raw_get(result, "count")
    if count is None:
        # The alerts spec types the domain, disposition and triage
        # listings as a single item, so the generated model parks the whole
        # envelope in `additional_properties`. `collection_items` already looks
        # there for the rows; without the same look here those three listings
        # had rows and no total.
        additional_properties = getattr(result, "additional_properties", None)
        if isinstance(additional_properties, Mapping):
            count = additional_properties.get("count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        return None
    return count


def _as_page(batch: list[PageItemT] | Page[PageItemT]) -> Page[PageItemT]:
    return batch if isinstance(batch, Page) else Page(items=batch)


def _page_cap(*, start: int, page_size: int, max_items: int | None) -> int:
    """Compute the maximum number of pages an exhaustive listing may fetch.

    Args:
        start: Zero-based offset the listing begins at.
        page_size: Number of items requested per page.
        max_items: Optional ceiling on the total items collected.

    Returns:
        A finite page cap sized to the request, never below 100.
    """
    if max_items is not None:
        return max(100, (start + max_items) // page_size + 2)
    return max(100, start // page_size + 1, _DEFAULT_PAGE_CAP)


class _Walk(Generic[PageItemT]):
    """Bookkeeping shared by the sync and async pagination loops."""

    def __init__(
        self,
        *,
        page_size: int,
        start: int,
        max_items: int | None,
        id_of: Callable[[PageItemT], object] | None,
        label: str,
        on_short_of_total: Literal["warn", "raise"],
        page_cap: int | None = None,
    ) -> None:
        if page_size <= 0:
            raise ValueError("page_size must be greater than 0")
        self.page_size = page_size
        self.offset = start
        self.max_items = max_items
        self.id_of = id_of
        self.label = label
        self.on_short_of_total = on_short_of_total
        self.yielded = 0
        self.pages_fetched = 0
        self.total: int | None = None
        self.max_pages = (
            _page_cap(start=start, page_size=page_size, max_items=max_items)
            if page_cap is None
            else page_cap
        )
        self.previous_page_ids: tuple[object, ...] | None = None

    def stop(self, reason: Literal["repeated_page", "page_cap", "short_of_total"]) -> NoReturn:
        """Raise the typed truncation error for this walk."""
        messages = {
            "repeated_page": (
                f"{self.label} listing stopped at start={self.offset}: the server re-served the "
                "previous page instead of advancing, so the collection cannot be read to the end."
            ),
            "page_cap": (
                f"{self.label} listing stopped after {self.max_pages} pages without exhausting "
                "the collection."
            ),
            "short_of_total": (
                f"{self.label} listing ran out of rows at start={self.offset}, short of the "
                f"{self.total} the server reported."
            ),
        }
        raise IncompleteListingError(
            messages[reason],
            reason=reason,
            label=self.label,
            pages_fetched=self.pages_fetched,
            next_start=self.offset,
            server_total=self.total,
        )

    def exhausted(self) -> bool:
        """Whether the caller's ``max_items`` bound has been reached."""
        return self.max_items is not None and self.yielded >= self.max_items

    def begin_page(self) -> None:
        """Account for one more request, raising when the page cap is hit."""
        self.pages_fetched += 1
        if self.pages_fetched > self.max_pages:
            self.stop("page_cap")

    def accept(self, page: Page[PageItemT]) -> list[PageItemT] | None:
        """Validate one page and return its items, or ``None`` when the walk ends."""
        raw_length = page.raw_length
        if page.total is not None:
            # A total below what has already been read is not a total: the
            # server is counting something else (a filtered view, an estimate).
            if page.total >= self.offset + raw_length:
                self.total = page.total
            else:
                # This warned only when a total had already been
                # accepted, so an implausible total arriving on page one was
                # dropped without a word -- exactly when the caller most wants
                # to know the server is counting something else.
                logger.warning(
                    "%s listing reported a total of %s at start=%s, below what it has already "
                    "returned; falling back to the short-page rule.",
                    self.label,
                    page.total,
                    self.offset,
                )
                self.total = None
        if raw_length == 0:
            if self.total is not None and self.offset < self.total:
                if self.on_short_of_total == "raise":
                    self.stop("short_of_total")
                logger.warning(
                    "%s listing ended at start=%s, short of the %s rows the server reported; "
                    "the collection may have changed while it was being read.",
                    self.label,
                    self.offset,
                    self.total,
                )
            return None
        if self.id_of is not None:
            page_ids = tuple(self.id_of(item) for item in page.items)
            # Every id ever seen was also kept in a set, which grew with
            # the whole collection and decided nothing: a page equal to the
            # previous one has no unseen ids by definition.
            if page_ids and page_ids == self.previous_page_ids:
                self.stop("repeated_page")
            self.previous_page_ids = page_ids
        return page.items

    def advance(self, page: Page[PageItemT]) -> bool:
        """Advance past a delivered page; ``False`` when the walk is done.

        A server-reported total is a reason to keep going, never a reason to
        stop early: services that report the page length as the count would
        otherwise truncate the walk at page one. A short page still ends the
        walk unless the total says rows remain.
        """
        self.offset += page.raw_length
        if self.total is not None and self.offset < self.total:
            return True
        # The documented rule for these endpoints: a short page means the
        # collection is exhausted.
        return page.raw_length >= self.page_size


def paginate(
    fetch_page: Callable[[int, int], list[PageItemT] | Page[PageItemT]],
    *,
    page_size: int,
    start: int = 0,
    max_items: int | None = None,
    id_of: Callable[[PageItemT], object] | None = None,
    label: str = "listing",
    on_short_of_total: Literal["warn", "raise"] = "warn",
    page_cap: int | None = None,
) -> Iterator[PageItemT]:
    """Yield every item across pages with a provable-progress guarantee.

    Hard rule 8 requires every pagination loop to make provable progress: this
    helper caps the page count and detects a page that repeats the previous
    page's identities without introducing new ones, so a server that ignores
    ``start`` and re-serves the same page forever raises
    ``IncompleteListingError`` instead of hanging or exhausting memory.

    Args:
        fetch_page: Callable taking ``(start, limit)`` and returning one page of
            items (an empty list signals exhaustion).
        page_size: Number of items to request per page; must be greater than 0.
        start: Zero-based offset to begin at.
        max_items: Optional ceiling on the number of items yielded.
        id_of: Optional identity extractor used for repeat detection; when
            omitted, only the page cap and short-page termination apply.
        label: Human-readable noun for the collection, used in messages.
        on_short_of_total: What to do when the server stops returning rows
            before its own reported total. ``"warn"`` (the default) logs and
            returns what was read, because a count can include rows the caller
            is not allowed to see. ``"raise"`` is for callers that write back
            what they read, where a short read deletes data.
        page_cap: Explicit ceiling on the pages fetched, for a caller that
            bounds the walk by something other than ``max_items``. The default
            derives it from ``start``, ``page_size`` and ``max_items``.

    Yields:
        Items in page order, up to ``max_items`` when provided.

    Raises:
        ValueError: When ``page_size`` is not greater than 0.
        IncompleteListingError: When the server stops advancing, the page cap is
            reached, or rows run out early under ``on_short_of_total="raise"``.
    """
    # The docstring's progress paragraph said "terminates with a WARNING", which stopped
    # being true once these stops began raising IncompleteListingError. It is the canonical
    # statement of the pagination policy, so being wrong about it is worse than being silent.
    #
    # A server that ignored ``start`` re-served one page forever.
    walk: _Walk[PageItemT] = _Walk(
        page_size=page_size,
        start=start,
        max_items=max_items,
        id_of=id_of,
        label=label,
        on_short_of_total=on_short_of_total,
        page_cap=page_cap,
    )
    while not walk.exhausted():
        walk.begin_page()
        page = _as_page(fetch_page(walk.offset, page_size))
        items = walk.accept(page)
        if items is None:
            return
        for item in items:
            yield item
            walk.yielded += 1
            if walk.exhausted():
                return
        if not walk.advance(page):
            return


async def paginate_async(
    fetch_page: Callable[[int, int], Awaitable[list[PageItemT] | Page[PageItemT]]],
    *,
    page_size: int,
    start: int = 0,
    max_items: int | None = None,
    id_of: Callable[[PageItemT], object] | None = None,
    label: str = "listing",
    on_short_of_total: Literal["warn", "raise"] = "warn",
    page_cap: int | None = None,
) -> AsyncIterator[PageItemT]:
    """Asynchronously yield every item across pages with the same progress guard.

    Async parity for :func:`paginate`; see it for the progress-guarantee
    contract.

    Args:
        fetch_page: Async callable taking ``(start, limit)`` and returning one
            page of items (an empty list signals exhaustion).
        page_size: Number of items to request per page; must be greater than 0.
        start: Zero-based offset to begin at.
        max_items: Optional ceiling on the number of items yielded.
        id_of: Optional identity extractor used for repeat detection.
        label: Human-readable noun for the collection, used in messages.
        on_short_of_total: What to do when the server stops returning rows
            before its own reported total. ``"warn"`` (the default) logs and
            returns what was read, because a count can include rows the caller
            is not allowed to see. ``"raise"`` is for callers that write back
            what they read, where a short read deletes data.
        page_cap: Explicit ceiling on the pages fetched, for a caller that
            bounds the walk by something other than ``max_items``. The default
            derives it from ``start``, ``page_size`` and ``max_items``.

    Yields:
        Items in page order, up to ``max_items`` when provided.

    Raises:
        ValueError: When ``page_size`` is not greater than 0.
        IncompleteListingError: When the server stops advancing, the page cap is
            reached, or rows run out early under ``on_short_of_total="raise"``.
    """
    walk: _Walk[PageItemT] = _Walk(
        page_size=page_size,
        start=start,
        max_items=max_items,
        id_of=id_of,
        label=label,
        on_short_of_total=on_short_of_total,
        page_cap=page_cap,
    )
    while not walk.exhausted():
        walk.begin_page()
        page = _as_page(await fetch_page(walk.offset, page_size))
        items = walk.accept(page)
        if items is None:
            return
        for item in items:
            yield item
            walk.yielded += 1
            if walk.exhausted():
                return
        if not walk.advance(page):
            return


def collection_items(result: object) -> list[object]:
    """Extract collection items from generated payloads or plain lists.

    Args:
        result: Generated collection payload or plain list.

    Returns:
        The resolved list of items, or an empty list when no items are present.
    """
    if result is None:
        return []
    if isinstance(result, list):
        return result
    items = raw_get(result, "items")
    if isinstance(items, list):
        return items
    additional_properties = getattr(result, "additional_properties", None)
    if isinstance(additional_properties, Mapping):
        raw_items = additional_properties.get("items")
        if isinstance(raw_items, list):
            return list(raw_items)
    return []


def bind_many(result: object, binder: Callable[[object], BoundT]) -> list[BoundT]:
    """Bind every item in a collection payload with one wrapper factory.

    Args:
        result: Generated collection payload or plain list.
        binder: Wrapper factory applied to each extracted item.

    Returns:
        Bound wrapper instances for each item in ``result``.
    """
    return [binder(item) for item in collection_items(result)]


def bind_page(result: object, binder: Callable[[object], BoundT]) -> Page[BoundT]:
    """Bind a collection payload into one ``Page``, keeping the server's count.

    ``bind_many`` returns only the items, so a ``fetch_page`` callable built on
    it hands the paginator a bare list and the walk falls back to the short-page
    rule: a server that clamps a page shorter than requested ends the listing
    even though its own ``count`` says rows remain. Binding through this helper
    keeps the server's count with the page.

    Args:
        result: Generated collection payload or plain list.
        binder: Wrapper factory applied to each extracted item.

    Returns:
        One page carrying the bound items, the server-reported total when the
        payload has one, and the raw row count the server returned.
    """
    # See Page.map.
    items = collection_items(result)
    return Page(
        items=[binder(item) for item in items],
        total=server_count(result),
        consumed=len(items),
    )


def bind_one(result: object | None, binder: Callable[[object], BoundT]) -> BoundT | None:
    """Bind one payload with a wrapper factory, preserving ``None``.

    Args:
        result: Generated payload or ``None``.
        binder: Wrapper factory applied when ``result`` is present.

    Returns:
        The bound wrapper instance, or ``None``.
    """
    if result is None:
        return None
    return binder(result)


def pythonize(value: Any) -> object | None:
    """Convert generated payloads into plain Python containers.

    Args:
        value: Generated model or scalar value to normalize.

    Returns:
        A plain Python value, or ``None`` when ``value`` is ``None``.
    """
    if value is None:
        return None
    return cast(object, raw_to_python(value))


def filtered_kwargs(**kwargs: Any) -> dict[str, object]:
    """Drop generated ``UNSET`` values before calling raw service operations.

    Args:
        **kwargs: Candidate keyword arguments for a generated client call.

    Returns:
        Keyword arguments with ``Unset`` values removed.
    """
    return {
        name: value
        for name, value in kwargs.items()
        if value is not UNSET and value.__class__.__name__ != "Unset"
    }
