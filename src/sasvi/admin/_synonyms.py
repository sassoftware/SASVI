# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""SAND synonym management.

The SAND synonym list at ``/admin/config/synonyms`` is a single resource: POST
replaces the entire list, DELETE clears it. This module wraps that wire shape
with item-level ergonomics (typed ``Synonym``, add/remove, sync-with-diff).

The server supports two encoding styles in the ``terms`` string:

- **Expansion**. ``"a,b,c"`` makes all terms mutually synonymous at index time.
- **Contraction**. ``"a,b,c=>d"`` rewrites ``a``, ``b`` and ``c`` to ``d`` at
  index time.

A search uses the list only when it asks for synonym mode, for example
``Search.text(..., modes=["synonym"])``, and the tenant's synonym settings and
the field's ``synonym`` feature are on.
"""

from __future__ import annotations

import builtins
import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal, cast

import httpx2

from .._errors_build import http_status_error as _http_status_error
from .._errors_build import malformed_success_error as _malformed_success_error
from .._generated.sand import errors as _sand_errors
from .._generated.sand.models.synonym import Synonym as GeneratedSynonym
from .._generated.sand.models.synonym_collection import SynonymCollection
from .._generated_reply import generated_reply, generated_reply_async
from .._runtime import _call_timeout, no_retry
from .._service_utils import Page, collection_items, paginate, paginate_async, server_count
from ..api._namespace import _LazyOp
from ..errors import AdminOperationError, ensure_admin_success
from ._base import admin_scoped
from ._transport import _positive_seconds

if TYPE_CHECKING:
    from .._generated.sand.api.configuration import create_synonyms as _create_synonyms_op
    from .._generated.sand.api.configuration import delete_synonyms as _delete_synonyms_op
else:
    # Imported on first use, so building a client loads none of them.
    _create_synonyms_op = _LazyOp("sasvi._generated.sand.api.configuration.create_synonyms")
    _delete_synonyms_op = _LazyOp("sasvi._generated.sand.api.configuration.delete_synonyms")

if TYPE_CHECKING:
    from ..api import SandAPI

logger = logging.getLogger(__name__)


SynonymKind = Literal["expansion", "contraction"]


DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS = 300.0
"""Per-call read timeout for writes to ``/admin/config/synonyms``.

Rewriting the synonym list makes SAND rebuild the analyzers that depend
on it before it answers, which took ~48 s per write on a mid-sized tenant
(live-measured 2026-09-16). That outlives the 30 s client-wide default, so the
two write paths carry their own read budget the way the index operations and
the configuration export do. The budget is bounded by
``SVIConfig.request_deadline_seconds`` when that is set: a 10 s deadline cuts
the write off at 10 s while the rebuild runs on server-side.
"""
# A synonym write timed out at the 30 s client-wide default while SAND rebuilt its analyzers.


@dataclass(frozen=True)
class Synonym:
    """One SAND synonym entry.

    Attributes:
        terms: Raw ``terms`` string as stored by SAND. Use the
            :meth:`expansion` / :meth:`contraction` constructors instead of
            assembling this string by hand.
        version: Representation version. Defaults to ``1`` (the only value
            the SAND server currently emits for individual entries).
    """

    terms: str
    version: int = 1

    @classmethod
    def expansion(cls, words: Sequence[str]) -> Synonym:
        """Build an expansion synonym (all words become equivalent).

        Args:
            words: Two or more terms. Order is preserved.

        Returns:
            A ``Synonym`` with ``terms`` encoded as ``"a,b,c"``.
        """
        cleaned = _validate_term_list(words, label="expansion")
        # An expansion makes terms equivalent, so it needs at
        # least two (the docstring promised "two or more").
        if len(cleaned) < 2:
            raise AdminOperationError("An expansion synonym needs two or more terms")
        return cls(terms=",".join(cleaned))

    @classmethod
    def contraction(cls, *, sources: Sequence[str], target: str) -> Synonym:
        """Build a contraction synonym (sources rewrite to target at index time).

        Args:
            sources: One or more source terms that should rewrite to ``target``.
            target: The canonical term that the sources collapse into.

        Returns:
            A ``Synonym`` with ``terms`` encoded as ``"a,b,c=>d"``.
        """
        cleaned_sources = _validate_term_list(sources, label="contraction sources")
        cleaned_target = _validate_single_term(target, label="contraction target")
        return cls(terms=f"{','.join(cleaned_sources)}=>{cleaned_target}")

    @classmethod
    def from_raw(cls, raw: GeneratedSynonym | dict[str, Any] | str) -> Synonym:
        """Lift a generated payload, plain dict, or raw ``terms`` string.

        Args:
            raw: A generated ``Synonym``, a mapping with ``terms`` and an
                optional ``version``, or the bare ``terms`` string.

        Returns:
            The typed entry.

        Raises:
            AdminOperationError: When ``terms`` is missing or malformed, or
                ``version`` is not an integer.
        """
        if isinstance(raw, str):
            terms = raw
            version = 1
        elif isinstance(raw, dict):
            terms = cast(str, raw.get("terms"))
            version = _parse_version(raw.get("version", 1))
        else:
            terms = cast(str, getattr(raw, "terms", None))
            version = _parse_version(getattr(raw, "version", 1))
        if not isinstance(terms, str) or not terms.strip():
            raise AdminOperationError("Synonym entry is missing a non-empty 'terms' string")
        _parse_terms(terms)
        return cls(terms=terms, version=version)

    @property
    def kind(self) -> SynonymKind:
        """Whether this entry is an expansion or a contraction."""
        return "contraction" if "=>" in self.terms else "expansion"

    @property
    def sources(self) -> list[str]:
        """The left-hand source terms.

        For an expansion this is the full term list; for a contraction it is
        the comma-separated list before ``=>``.
        """
        sources, _ = _parse_terms(self.terms)
        return sources

    @property
    def target(self) -> str | None:
        """The contraction target, or ``None`` for an expansion."""
        _, target = _parse_terms(self.terms)
        return target

    def to_generated(self) -> GeneratedSynonym:
        """Return the generated SAND synonym payload for this entry."""
        return GeneratedSynonym(version=self.version, terms=self.terms)


@dataclass(frozen=True)
class SynonymSyncPlan:
    """Plan returned by :meth:`SynonymsService.sync`.

    Attributes:
        added: Synonyms that are in ``desired`` but not currently on the server.
        removed: Synonyms that are on the server but not in ``desired``.
        unchanged: Synonyms present in both.
        baseline: The full set of synonyms the plan was computed against.
    """

    added: list[Synonym]
    removed: list[Synonym]
    unchanged: list[Synonym]
    baseline: list[Synonym] = field(default_factory=list)

    @property
    def is_noop(self) -> bool:
        """Whether applying this plan would add and remove nothing."""
        return not self.added and not self.removed


class SynonymsService:
    """Service for the SAND synonym list at ``/admin/config/synonyms``.

    The underlying API is single-collection POST (replace-all). This service
    adds typed entries, item-level convenience methods, and a sync/diff helper.

    Args:
        sand_api: Generated SAND API namespace.
    """

    def __init__(self, *, sand_api: SandAPI) -> None:
        """Bind the service to a generated SAND API namespace.

        Args:
            sand_api: Generated SAND API namespace.
        """
        self._sand_api = admin_scoped(sand_api)

    def __repr__(self) -> str:
        """Return a debug representation."""
        return "SynonymsService()"

    def list(
        self,
        *,
        page_size: int = 100,
        max_items: int | None = None,
        on_short_of_total: Literal["warn", "raise"] = "warn",
    ) -> builtins.list[Synonym]:
        """Return every synonym currently configured.

        Args:
            page_size: Page size used while paginating.
            max_items: Optional cap on the number of synonyms returned.
            on_short_of_total: Passed to the paginator; ``"raise"`` refuses a
                short read, which the read-modify-write callers need.

        Returns:
            Every synonym the server returned.

        Raises:
            IncompleteListingError: When the listing could not be finished.
        """

        def fetch(offset: int, limit: int) -> Page[Synonym]:
            page = ensure_admin_success(self._sand_api.get_synonyms(start=offset, limit=limit))
            return _synonym_page(page)

        # The guards live in the shared paginator now. `add`,
        # `remove` and `sync` write back exactly what this returns, so a read
        # that stops short would delete the entries it never saw: those callers
        # ask for the strict mode, and this listing inherits it.
        return [
            synonym
            for synonym in paginate(
                fetch,
                page_size=page_size,
                max_items=max_items,
                # The synonym `terms` string is the entry's stable identity.
                id_of=lambda synonym: synonym.terms,
                label="Synonym",
                on_short_of_total=on_short_of_total,
            )
        ]

    async def list_async(
        self,
        *,
        page_size: int = 100,
        max_items: int | None = None,
        on_short_of_total: Literal["warn", "raise"] = "warn",
    ) -> builtins.list[Synonym]:
        """Async variant of :meth:`list`.

        Args:
            page_size: Page size used while paginating.
            max_items: Optional cap on the number of synonyms returned.
            on_short_of_total: Passed to the paginator; ``"raise"`` refuses a
                short read.

        Returns:
            Every synonym the server returned.

        Raises:
            IncompleteListingError: When the listing could not be finished.
        """

        async def fetch(offset: int, limit: int) -> Page[Synonym]:
            page = ensure_admin_success(
                await self._sand_api.get_synonyms_async(start=offset, limit=limit)
            )
            return _synonym_page(page)

        return [
            synonym
            async for synonym in paginate_async(
                fetch,
                page_size=page_size,
                max_items=max_items,
                id_of=lambda synonym: synonym.terms,
                label="Synonym",
                on_short_of_total=on_short_of_total,
            )
        ]

    def replace(
        self,
        synonyms: Sequence[Synonym],
        *,
        timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS,
    ) -> builtins.list[Synonym]:
        """Replace the entire synonym list with ``synonyms``.

        Args:
            synonyms: Desired synonym entries. An empty sequence clears the
                list with :meth:`clear`, because SAND refuses an empty collection.
            timeout: Read budget in seconds for this write. SAND rebuilds the
                dependent analyzers before answering, which outlives the
                client-wide default (see
                :data:`DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS`).

        Returns:
            The synonyms reported by the server after replacement.

        Raises:
            AdminOperationError: When the generated SAND client is missing or
                the server rejects the write.
            MalformedResponseError: When the server accepted the write but its
                answer cannot be read.
            ValueError: When ``timeout`` is not a positive number.
        """
        # SAND answers a POST of an empty collection with 400 "The list of
        # synonyms is empty", so clearing the list through replace, sync or remove
        # failed, and a sync back to an empty baseline left the added entries behind.
        if not synonyms:
            self.clear(timeout=timeout)
            return []
        response = self._write(timeout=timeout, body=_build_collection(synonyms))
        return _replaced(response)

    async def replace_async(
        self,
        synonyms: Sequence[Synonym],
        *,
        timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS,
    ) -> builtins.list[Synonym]:
        """Async variant of :meth:`replace`.

        Args:
            synonyms: Desired synonym entries.
            timeout: Read budget in seconds for this write.

        Returns:
            The synonyms reported by the server after replacement.

        Raises:
            AdminOperationError: As for :meth:`replace`.
            MalformedResponseError: As for :meth:`replace`.
            ValueError: As for :meth:`replace`.
        """
        if not synonyms:
            await self.clear_async(timeout=timeout)
            return []
        response = await self._write_async(timeout=timeout, body=_build_collection(synonyms))
        return _replaced(response)

    def clear(self, *, timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS) -> None:
        """Delete every synonym.

        Args:
            timeout: Read budget in seconds for this write, for the same reason
                as :meth:`replace`.

        The DELETE is sent once. A read timeout while SAND rebuilds raises
        ``NetworkError`` with ``outcome_unknown=True`` instead of resending it
        and starting a second rebuild.

        Raises:
            AdminOperationError: When the generated SAND client is missing or
                the server rejects the write.
            NetworkError: When the response was lost; the clear may have run.
            ValueError: When ``timeout`` is not a positive number.
        """
        # DELETE is in the idempotent retry set, so a read timeout while
        # SAND rebuilt its analyzers (~48 s live) resent the DELETE and started a
        # second rebuild. The repeat is pure cost: the caller gets the timeout
        # with outcome_unknown and decides.
        with no_retry():
            self._write(timeout=timeout)

    async def clear_async(self, *, timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS) -> None:
        """Async variant of :meth:`clear`.

        Args:
            timeout: Read budget in seconds for this write.

        Raises:
            AdminOperationError: As for :meth:`clear`.
            NetworkError: As for :meth:`clear`.
            ValueError: As for :meth:`clear`.
        """
        with no_retry():
            await self._write_async(timeout=timeout)

    def _generated_client(self) -> Any:
        generated = getattr(self._sand_api, "_client", None)
        if generated is None:
            raise AdminOperationError(
                "SAND synonym writes need the generated SAND client",
                remediation="Build the client with SVIClient so client.api.sand exists.",
            )
        return generated

    def _write(self, *, timeout: float, body: SynonymCollection | None = None) -> httpx2.Response:
        """POST ``body`` as the whole synonym list, or DELETE the list when it is ``None``."""
        # Both writes make SAND rebuild its analyzers and outlive the
        # client-wide default, so each runs under its own timeout.
        # They go through the generated bindings now, and the reply's
        # status and body are checked here, as the index writes explain.
        client = self._generated_client()
        with _call_timeout(_positive_seconds("timeout", timeout)):
            if body is None:
                reply = generated_reply(
                    lambda: _delete_synonyms_op.sync_detailed(client=client), _sand_errors
                )
            else:
                reply = generated_reply(
                    lambda: _create_synonyms_op.sync_detailed(client=client, body=body),
                    _sand_errors,
                )
        return _written(reply.as_response())

    async def _write_async(
        self, *, timeout: float, body: SynonymCollection | None = None
    ) -> httpx2.Response:
        """Async variant of :meth:`_write`."""
        client = self._generated_client()
        with _call_timeout(_positive_seconds("timeout", timeout)):
            if body is None:
                reply = await generated_reply_async(
                    lambda: _delete_synonyms_op.asyncio_detailed(client=client), _sand_errors
                )
            else:
                reply = await generated_reply_async(
                    lambda: _create_synonyms_op.asyncio_detailed(client=client, body=body),
                    _sand_errors,
                )
        return _written(reply.as_response())

    def add(
        self,
        synonym: Synonym,
        *,
        timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS,
    ) -> builtins.list[Synonym]:
        """Add one synonym to the existing list (read-modify-write).

        No-ops if a byte-for-byte identical ``terms`` string is already present.

        The write is unguarded: the call reads the whole list and replaces it,
        and the SAND spec declares no precondition header on the replace, so a
        synonym someone else adds between the read and the write is dropped.
        Keep synonym edits to one writer at a time.

        Args:
            synonym: The entry to add.
            timeout: Read budget in seconds for the write, as in :meth:`replace`.

        Returns:
            The synonym list as it stands after the call.

        Raises:
            AdminOperationError: When the server rejects the write.
            IncompleteListingError: When the current list could not be read in
                full, because the write would then drop what it never saw.
        """
        # The alert-plane updates gained ``If-Match``. This write cannot, because the spec
        # has no precondition header for it.
        current = self.list(on_short_of_total="raise")
        if any(existing.terms == synonym.terms for existing in current):
            return current
        return self.replace([*current, synonym], timeout=timeout)

    async def add_async(
        self,
        synonym: Synonym,
        *,
        timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS,
    ) -> builtins.list[Synonym]:
        """Async variant of :meth:`add`.

        Args:
            synonym: The entry to add.
            timeout: Read budget in seconds for the write.

        Returns:
            The synonym list as it stands after the call.

        Raises:
            AdminOperationError: As for :meth:`add`.
            IncompleteListingError: As for :meth:`add`.
        """
        current = await self.list_async(on_short_of_total="raise")
        if any(existing.terms == synonym.terms for existing in current):
            return current
        return await self.replace_async([*current, synonym], timeout=timeout)

    def remove(
        self,
        synonym: Synonym | str,
        *,
        timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS,
    ) -> builtins.list[Synonym]:
        """Remove one synonym from the existing list (read-modify-write).

        The write is unguarded: the call reads the whole list and replaces it,
        and the SAND spec declares no precondition header on the replace, so a
        synonym someone else adds between the read and the write is dropped.
        Keep synonym edits to one writer at a time.

        Args:
            synonym: A ``Synonym`` instance or the raw ``terms`` string to drop.
            timeout: Read budget in seconds for the write, as in :meth:`replace`.

        Returns:
            The synonym list as it stands after the call.

        Raises:
            AdminOperationError: When the server rejects the write.
            IncompleteListingError: When the current list could not be read in
                full, because the write would then drop what it never saw.
        """
        # See add.
        target_terms = synonym.terms if isinstance(synonym, Synonym) else synonym
        current = self.list(on_short_of_total="raise")
        next_state = [item for item in current if item.terms != target_terms]
        if len(next_state) == len(current):
            return current
        return self.replace(next_state, timeout=timeout)

    async def remove_async(
        self,
        synonym: Synonym | str,
        *,
        timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS,
    ) -> builtins.list[Synonym]:
        """Async variant of :meth:`remove`.

        Args:
            synonym: A ``Synonym`` instance or the raw ``terms`` string to drop.
            timeout: Read budget in seconds for the write.

        Returns:
            The synonym list as it stands after the call.

        Raises:
            AdminOperationError: As for :meth:`remove`.
            IncompleteListingError: As for :meth:`remove`.
        """
        target_terms = synonym.terms if isinstance(synonym, Synonym) else synonym
        current = await self.list_async(on_short_of_total="raise")
        next_state = [item for item in current if item.terms != target_terms]
        if len(next_state) == len(current):
            return current
        return await self.replace_async(next_state, timeout=timeout)

    def sync(
        self,
        desired: Sequence[Synonym],
        *,
        dry_run: bool = False,
        timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS,
    ) -> SynonymSyncPlan:
        """Diff the current synonym list against ``desired`` and (optionally) apply.

        An entry's identity is its exact ``terms`` string: ``"a,b"`` and
        ``"b, a"`` are two entries, and the second replaces the first with a
        full rewrite. A ``terms`` string that appears twice in ``desired`` is
        planned and written once.

        Args:
            desired: The target synonym set.
            dry_run: When True, return the computed plan without applying it.
            timeout: Read budget in seconds for the write, as in :meth:`replace`.

        Returns:
            A ``SynonymSyncPlan`` describing the diff (and applied result when
            ``dry_run`` is False).

        Raises:
            AdminOperationError: When the server rejects the write.
            IncompleteListingError: When the current list could not be read in
                full, because the write would then drop what it never saw.
        """
        current = self.list(on_short_of_total="raise")
        plan, to_write = _sync_plan(current, desired)
        if dry_run or plan.is_noop:
            return plan
        self.replace(to_write, timeout=timeout)
        return plan

    async def sync_async(
        self,
        desired: Sequence[Synonym],
        *,
        dry_run: bool = False,
        timeout: float = DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS,
    ) -> SynonymSyncPlan:
        """Async variant of :meth:`sync`.

        Args:
            desired: The target synonym set.
            dry_run: When True, return the computed plan without applying it.
            timeout: Read budget in seconds for the write.

        Returns:
            A ``SynonymSyncPlan`` describing the diff.

        Raises:
            AdminOperationError: As for :meth:`sync`.
            IncompleteListingError: As for :meth:`sync`.
        """
        current = await self.list_async(on_short_of_total="raise")
        plan, to_write = _sync_plan(current, desired)
        if dry_run or plan.is_noop:
            return plan
        await self.replace_async(to_write, timeout=timeout)
        return plan


def _synonym_page(page: Any) -> Page[Synonym]:
    """Bind one ``GET /admin/config/synonyms`` answer into a page."""
    items = collection_items(page)
    return Page(
        items=[Synonym.from_raw(cast(GeneratedSynonym, item)) for item in items],
        total=server_count(page),
        consumed=len(items),
    )


def _replaced(response: httpx2.Response) -> builtins.list[Synonym]:
    """Read the synonyms a replace-all POST answered with.

    Raises:
        MalformedResponseError: When the accepted write's answer cannot be read.
    """
    # A body that decoded but did not fit the collection raised a raw
    # TypeError or ValueError, and the JSON errors carried no status.
    payload = _synonym_json(response)
    try:
        collection = SynonymCollection.from_dict(payload)
        return [
            Synonym.from_raw(cast(GeneratedSynonym, item)) for item in collection_items(collection)
        ]
    except (AdminOperationError, AttributeError, KeyError, TypeError, ValueError) as exc:
        # The write was accepted; an entry the parser refuses (a typed version
        # error included) is still a malformed answer carrying the status.
        raise _malformed_success_error(
            "admin",
            "replacing the synonyms",
            status_code=response.status_code,
            content=response.content,
        ) from exc


def _written(response: httpx2.Response) -> httpx2.Response:
    """Return a synonym write's response, refusing a failed status.

    Raises:
        AdminOperationError: When the server rejected the write.
    """
    if response.status_code not in {200, 201, 204}:
        # Route the rejection through the shared status converter so
        # this write fails with the same typed subclass, HTTP status and
        # server error code as every other admin call, instead of a bare
        # AdminOperationError that reports neither.
        raise _http_status_error(
            "admin",
            "writing the synonyms",
            status_code=response.status_code,
            content=response.content,
        )
    return response


def _sync_plan(
    current: Sequence[Synonym], desired: Sequence[Synonym]
) -> tuple[SynonymSyncPlan, builtins.list[Synonym]]:
    """Diff ``current`` against ``desired``; return the plan and what to write."""
    desired_terms = {item.terms: item for item in desired}
    current_terms = {item.terms: item for item in current}
    added = [item for terms, item in desired_terms.items() if terms not in current_terms]
    removed = [item for terms, item in current_terms.items() if terms not in desired_terms]
    unchanged = [item for terms, item in current_terms.items() if terms in desired_terms]
    plan = SynonymSyncPlan(
        added=added,
        removed=removed,
        unchanged=unchanged,
        baseline=list(current),
    )
    # The plan deduplicated `desired` through the dict, but the POST
    # carried the sequence as given, so a repeated entry reached SAND twice.
    return plan, list(desired_terms.values())


def _synonym_json(response: httpx2.Response) -> dict[str, Any]:
    """Return the JSON object a synonym write answered with.

    Args:
        response: The raw synonym-write response.

    Returns:
        The decoded JSON object, or an empty collection when the server
        answered without a body.

    Raises:
        MalformedResponseError: When the body is present but is not a JSON
            object. The write was accepted.
    """
    if not response.content:
        return {"items": []}
    try:
        payload = response.json()
    except ValueError as exc:
        raise _malformed_success_error(
            "admin",
            "replacing the synonyms",
            status_code=response.status_code,
            content=response.content,
        ) from exc
    if not isinstance(payload, dict):
        raise _malformed_success_error(
            "admin",
            "replacing the synonyms",
            status_code=response.status_code,
            content=response.content,
        )
    return cast(dict[str, Any], payload)


def _parse_version(value: Any) -> int:
    """Return the integer representation version of a raw entry.

    Raises:
        AdminOperationError: When ``value`` is neither an integer nor a string
            holding one.
    """
    if value is None or value.__class__.__name__ == "Unset":
        return 1
    if isinstance(value, bool):
        raise AdminOperationError(f"Synonym entry version must be an integer, got {value!r}")
    if isinstance(value, int):
        return value
    # `int("latest")` escaped as a bare ValueError from a dict payload.
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError as exc:
            raise AdminOperationError(
                f"Synonym entry version must be an integer, got {value!r}"
            ) from exc
    raise AdminOperationError(f"Synonym entry version must be an integer, got {value!r}")


def _build_collection(synonyms: Sequence[Synonym]) -> SynonymCollection:
    body = SynonymCollection(items=[item.to_generated() for item in synonyms])
    return body


def _validate_term_list(words: Sequence[str], *, label: str) -> list[str]:
    cleaned: list[str] = []
    for word in words:
        token = _validate_single_term(word, label=label)
        cleaned.append(token)
    if not cleaned:
        raise AdminOperationError(f"{label} must contain at least one term")
    if len(cleaned) != len(set(cleaned)):
        raise AdminOperationError(f"{label} cannot contain duplicate terms")
    return cleaned


def _validate_single_term(value: str, *, label: str) -> str:
    if not isinstance(value, str):
        raise AdminOperationError(f"{label} must be a string, got {type(value).__name__}")
    token = value.strip()
    if not token:
        raise AdminOperationError(f"{label} cannot be empty or whitespace-only")
    if "," in token or "=>" in token:
        raise AdminOperationError(
            f"{label} cannot contain ',' or '=>' (got {value!r}); these are the SAND separators"
        )
    return token


def _parse_terms(terms: str) -> tuple[list[str], str | None]:
    if "=>" in terms:
        left, _, right = terms.partition("=>")
        sources = [token.strip() for token in left.split(",") if token.strip()]
        target = right.strip()
        if not sources:
            raise AdminOperationError(f"Contraction synonym has no source terms: {terms!r}")
        if not target:
            raise AdminOperationError(f"Contraction synonym has no target term: {terms!r}")
        # `partition` kept everything after the first arrow as the
        # target, so "a=>b=>c" parsed with the target "b=>c".
        if "," in target or "=>" in target:
            raise AdminOperationError(
                f"Contraction synonym must have exactly one target term: {terms!r}"
            )
        return sources, target
    sources = [token.strip() for token in terms.split(",") if token.strip()]
    if not sources:
        raise AdminOperationError(f"Expansion synonym has no terms: {terms!r}")
    return sources, None
