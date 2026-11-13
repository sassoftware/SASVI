# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alert domain configuration records and the ``DomainsService`` handle."""

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, cast

from .._generated.alerts.models.domain_rep import DomainRep
from .._generated.alerts.types import UNSET
from .._service_utils import Page, bind_many, bind_one, bind_page, paginate, paginate_async
from ..errors import AdminOperationError
from ..handles import raw_str
from ._base import (
    _AdminServiceBase,
    _AlertAdminRecord,
    _bind_with_etag,
    _fill_path_id,
    _first_page,
    _given,
    _given_header,
    _resolve_body,
    _TypedInput,
    _update_conflicts,
)
from ._queues import QueueRecord
from ._records import ScenarioTagRecord
from ._strategies import StrategyRecord

if TYPE_CHECKING:
    from ..api import AlertsAPI

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class DomainInput(_TypedInput):
    """Typed input for creating or replacing an alert domain.

    ``None`` fields are left unset so the server applies its defaults.

    Attributes:
        domain_name: Display name (required).
        domain_id: Domain id; filled from the path on ``update`` when omitted.
        domain_description: Descriptive text.
        score_aggregation_policy: How alert scores aggregate in the domain.
        user_created_domain: Whether the domain was created by a user.
        assignment_enabled_flag: Whether alerts can be assigned to users.
        disposition_reason_reference_table_name: Reference list of
            disposition reasons.
        default_manual_alert_score: Score given to manually created alerts.
        default_alert_score: Score given to alerts without one.
        solution_id: Owning solution id.
        prompt_for_sfe_reason_code: Whether dispositions prompt for a
            scenario-fired-event reason.
        suppress_queue_id: Queue suppressed alerts are moved to.
        sfe_disposition_reason_productivity_mapping_json: Reason-to-
            productivity mapping, as a raw mapping.
    """

    _rep_class: ClassVar[type[Any]] = DomainRep
    _wire_keys: ClassVar[Mapping[str, str]] = {
        "prompt_for_sfe_reason_code": "promptForSFEReasonCode",
    }

    domain_name: str
    domain_id: str | None = None
    domain_description: str | None = None
    score_aggregation_policy: str | None = None
    user_created_domain: bool | None = None
    assignment_enabled_flag: bool | None = None
    disposition_reason_reference_table_name: str | None = None
    default_manual_alert_score: int | None = None
    default_alert_score: int | None = None
    solution_id: str | None = None
    prompt_for_sfe_reason_code: bool | None = None
    suppress_queue_id: str | None = None
    sfe_disposition_reason_productivity_mapping_json: Mapping[str, Any] | None = None

    def to_payload(self) -> DomainRep:
        """Return the generated ``DomainRep`` (``None`` fields stay ``UNSET``)."""
        return cast(DomainRep, _TypedInput.to_payload(self))


def _domain_update_spec(domain_id: str, spec: DomainInput | None) -> DomainInput | None:
    return cast(DomainInput | None, _fill_path_id(spec, field="domain_id", value=domain_id))


class DomainRecord(_AlertAdminRecord):
    """Curated record for one alert domain."""

    _hidden_raw_keys = frozenset({"links"})

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"domain_id={self.domain_id!r}"]
        if self.domain_name:
            parts.append(f"name={self.domain_name!r}")
        if self.score_aggregation_policy:
            parts.append(f"score_policy={self.score_aggregation_policy!r}")
        return f"Domain({', '.join(parts)})"

    @property
    def domain_id(self) -> str | None:
        """The alert domain's identifier."""
        return raw_str(self.raw, "domain_id", "domainId")

    @property
    def id(self) -> str | None:
        """The alert domain's identifier (alias for ``domain_id``)."""
        return self.domain_id

    @property
    def domain_name(self) -> str | None:
        """The alert domain's display name."""
        return raw_str(self.raw, "domain_name", "domainName")

    @property
    def domain_description(self) -> str | None:
        """The alert domain's descriptive text."""
        return raw_str(self.raw, "domain_description", "domainDescription")

    @property
    def score_aggregation_policy(self) -> str | None:
        """The policy used to aggregate alert scores within this domain."""
        return raw_str(self.raw, "score_aggregation_policy", "scoreAggregationPolicy")


class DomainsService(_AdminServiceBase):
    """Service for listing and inspecting alert domains."""

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def list(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[DomainRecord]:
        """List alert domains.

        Reads one page. A WARNING is logged when the server reports more
        domains than the page holds and neither ``start`` nor ``limit``
        was passed. :meth:`list_all` reads every page.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound records for one page.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return _first_page(
            self._list_page(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="alert domains",
            start=start,
            limit=limit,
            reader="list_all()",
        )

    async def list_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[DomainRecord]:
        """Async variant of :meth:`list`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound records for one page.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return _first_page(
            await self._list_page_async(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="alert domains",
            start=start,
            limit=limit,
            reader="list_all_async()",
        )

    def _list_page(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[DomainRecord]:
        """Fetch one page, keeping the server's reported collection count.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound records with the server's total.
        """
        # `list()` bound straight to a list, which threw the collection
        # envelope away. Nothing could then tell a caller that the 10 rows in
        # hand were the first page of 37.
        return bind_page(
            self._invoke(
                self._api.get_domains,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            DomainRecord,
        )

    async def _list_page_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[DomainRecord]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound records with the server's total.
        """
        return bind_page(
            await self._invoke_async(
                self._api.get_domains_async,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            DomainRecord,
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[DomainRecord]:
        """List every one of the domains, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound records across every page.

        Raises:
            AdminOperationError: When ``batch_size`` is not positive or the
                server rejects a page.
            IncompleteListingError: When the server stops advancing or the
                page cap is reached. The offset to resume from is on the error.
        """
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")
        return list(
            paginate(
                lambda start, limit: self._list_page(
                    start=start, limit=limit, sort_by=sort_by, filter_=filter_
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.id,
                label="alert domains",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[DomainRecord]:
        """Async variant of :meth:`list_all`.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound records across every page.

        Raises:
            AdminOperationError: As for :meth:`list_all`.
            IncompleteListingError: As for :meth:`list_all`.
        """
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")

        async def fetch(start: int, limit: int) -> Page[DomainRecord]:
            return await self._list_page_async(
                start=start, limit=limit, sort_by=sort_by, filter_=filter_
            )

        return [
            record
            async for record in paginate_async(
                fetch,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.id,
                label="alert domains",
            )
        ]

    def get(self, *, domain_id: str) -> DomainRecord | None:
        """Fetch one alert domain by id.

        Args:
            domain_id: Domain identifier.

        Returns:
            The bound domain record, or ``None`` when not found.
        """
        return cast(
            DomainRecord | None,
            _bind_with_etag(
                self._invoke(self._api.get_domain_detailed, domain_id=domain_id),
                DomainRecord,
            ),
        )

    async def get_async(self, *, domain_id: str) -> DomainRecord | None:
        """Asynchronously fetch one alert domain by id.

        Args:
            domain_id: Domain identifier.

        Returns:
            The bound domain record, or ``None`` when not found.
        """
        return cast(
            DomainRecord | None,
            _bind_with_etag(
                await self._invoke_async(self._api.get_domain_detailed_async, domain_id=domain_id),
                DomainRecord,
            ),
        )

    def create(
        self,
        *,
        spec: DomainInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> DomainRecord | None:
        """Create an alert domain.

        Args:
            spec: Typed domain input.
            body: Advanced escape hatch: a raw or generated ``DomainRep``
                payload sent as is. Mutually exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created bound domain record.

        Raises:
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, or the server rejects the call.
        """
        payload = _resolve_body(spec=spec, body=body, noun="domain")
        return cast(
            DomainRecord | None,
            bind_one(
                self._invoke(
                    self._api.create_domains,
                    body=payload,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                DomainRecord,
            ),
        )

    async def create_async(
        self,
        *,
        spec: DomainInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> DomainRecord | None:
        """Asynchronously create an alert domain.

        Args:
            spec: Typed domain input.
            body: Raw or generated ``DomainRep`` payload, mutually exclusive
                with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created bound domain record.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        payload = _resolve_body(spec=spec, body=body, noun="domain")
        return cast(
            DomainRecord | None,
            bind_one(
                await self._invoke_async(
                    self._api.create_domains_async,
                    body=payload,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                DomainRecord,
            ),
        )

    def update(
        self,
        *,
        domain_id: str,
        spec: DomainInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> DomainRecord | None:
        """Replace an alert domain by id.

        Pass ``if_match=record.etag`` from the :meth:`get` the edit is based on
        to guard the whole read-modify-write. Without it the current ETag is
        read just before the PUT, which only covers the time between those two
        requests. Whether the tenant honours ``If-Match`` on this route is not
        yet verified live.

        Args:
            domain_id: Domain identifier. Filled into ``spec.domain_id`` when
                the spec leaves it empty.
            spec: Typed replacement.
            body: Advanced escape hatch: a raw or generated ``DomainRep``
                payload sent as is. Mutually exclusive with ``spec``.
            if_match: ETag the domain must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound domain record.

        Raises:
            AdminConflictError: When the domain changed since the ETag was read
                (HTTP 412).
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec carries a different id, or the server rejects
                the call.
        """
        payload = _resolve_body(spec=_domain_update_spec(domain_id, spec), body=body, noun="domain")
        label = f"domain {domain_id!r}"
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke(self._api.get_domain_detailed, domain_id=domain_id),
        )
        with _update_conflicts(label):
            result = self._invoke(
                self._api.update_domain,
                domain_id=domain_id,
                body=payload,
                if_match=_given(precondition, UNSET),
            )
        return cast(DomainRecord | None, bind_one(result, DomainRecord))

    async def update_async(
        self,
        *,
        domain_id: str,
        spec: DomainInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> DomainRecord | None:
        """Asynchronously replace an alert domain by id.

        Args:
            domain_id: Domain identifier.
            spec: Typed replacement.
            body: Raw or generated ``DomainRep`` payload, mutually exclusive
                with ``spec``.
            if_match: ETag the domain must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound domain record.

        Raises:
            AdminConflictError: When the domain changed since the ETag was read
                (HTTP 412).
            AdminOperationError: As for :meth:`update`.
        """
        payload = _resolve_body(spec=_domain_update_spec(domain_id, spec), body=body, noun="domain")
        label = f"domain {domain_id!r}"
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke_async(
                self._api.get_domain_detailed_async, domain_id=domain_id
            ),
        )
        with _update_conflicts(label):
            result = await self._invoke_async(
                self._api.update_domain_async,
                domain_id=domain_id,
                body=payload,
                if_match=_given(precondition, UNSET),
            )
        return cast(DomainRecord | None, bind_one(result, DomainRecord))

    def delete(self, *, domain_id: str) -> None:
        """Delete an alert domain by id.

        The SDK runs no referential pre-check; the server refuses a domain
        that still owns queues.

        Args:
            domain_id: Domain identifier.

        Raises:
            AdminNotFoundError: When no domain has that id (HTTP 404).
            AdminConflictError: When the server reports a conflict (HTTP 409).
            AdminOperationError: When the server refuses the delete for any
                other reason, such as a domain that still owns queues
                (HTTP 400).
        """
        self._invoke(self._api.delete_domain, domain_id=domain_id)

    async def delete_async(self, *, domain_id: str) -> None:
        """Asynchronously delete an alert domain by id.

        Args:
            domain_id: Domain identifier.

        Raises:
            AdminNotFoundError: As for :meth:`delete`.
            AdminConflictError: As for :meth:`delete`.
            AdminOperationError: As for :meth:`delete`.
        """
        await self._invoke_async(self._api.delete_domain_async, domain_id=domain_id)

    def queues(
        self,
        *,
        domain_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[QueueRecord]:
        """List queues that belong to one domain.

        Args:
            domain_id: Domain identifier.
            start: Optional zero-based page offset.
            limit: Optional maximum number of queues to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound queue records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return bind_many(
            self._invoke(
                self._api.get_domain_queues,
                domain_id=domain_id,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            QueueRecord,
        )

    async def queues_async(
        self,
        *,
        domain_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[QueueRecord]:
        """Asynchronously list queues that belong to one domain.

        Args:
            domain_id: Domain identifier.
            start: Optional zero-based page offset.
            limit: Optional maximum number of queues to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound queue records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return bind_many(
            await self._invoke_async(
                self._api.get_domain_queues_async,
                domain_id=domain_id,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            QueueRecord,
        )

    def strategies(
        self,
        *,
        domain_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[StrategyRecord]:
        """List strategies that belong to one domain.

        Reads one page. :meth:`strategies_page` returns the same rows with the
        server's total.

        Args:
            domain_id: Domain identifier.
            start: Optional zero-based page offset.
            limit: Optional maximum number of strategies to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound strategy records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return self.strategies_page(
            domain_id=domain_id,
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
            accept_item=accept_item,
        ).items

    async def strategies_async(
        self,
        *,
        domain_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[StrategyRecord]:
        """Asynchronously list strategies that belong to one domain.

        Reads one page. :meth:`strategies_page_async` returns the same rows
        with the server's total.

        Args:
            domain_id: Domain identifier.
            start: Optional zero-based page offset.
            limit: Optional maximum number of strategies to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound strategy records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return (
            await self.strategies_page_async(
                domain_id=domain_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            )
        ).items

    def strategies_page(
        self,
        *,
        domain_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[StrategyRecord]:
        """Fetch one page of a domain's strategies, keeping the server's count.

        ``page.items`` holds the records and ``page.total`` the number of
        strategies the server reports for the domain.

        Args:
            domain_id: Domain identifier.
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound strategy records with the server's total.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # `strategies()` bound straight to a list, so a caller could not
        # tell 10 strategies from the first 10 of 40.
        return bind_page(
            self._invoke(
                self._api.get_strategies_by_domain,
                domain_id=domain_id,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            StrategyRecord,
        )

    async def strategies_page_async(
        self,
        *,
        domain_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[StrategyRecord]:
        """Async variant of :meth:`strategies_page`.

        Args:
            domain_id: Domain identifier.
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound strategy records with the server's total.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return bind_page(
            await self._invoke_async(
                self._api.get_strategies_by_domain_async,
                domain_id=domain_id,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            StrategyRecord,
        )

    def tags(
        self,
        *,
        domain_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[ScenarioTagRecord]:
        """List scenario tags that belong to one domain.

        Args:
            domain_id: Domain identifier.
            start: Optional zero-based page offset.
            limit: Optional maximum number of tags to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound scenario-tag records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            builtins.list[ScenarioTagRecord],
            bind_many(
                self._invoke(
                    self._api.get_tags,
                    domain_id=domain_id,
                    start=_given(start, UNSET),
                    limit=_given(limit, UNSET),
                    sort_by=_given(sort_by, UNSET),
                    filter_=_given(filter_, UNSET),
                    accept_item=_given_header(accept_item, UNSET),
                ),
                ScenarioTagRecord,
            ),
        )

    async def tags_async(
        self,
        *,
        domain_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[ScenarioTagRecord]:
        """Asynchronously list scenario tags that belong to one domain.

        Args:
            domain_id: Domain identifier.
            start: Optional zero-based page offset.
            limit: Optional maximum number of tags to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound scenario-tag records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            builtins.list[ScenarioTagRecord],
            bind_many(
                await self._invoke_async(
                    self._api.get_tags_async,
                    domain_id=domain_id,
                    start=_given(start, UNSET),
                    limit=_given(limit, UNSET),
                    sort_by=_given(sort_by, UNSET),
                    filter_=_given(filter_, UNSET),
                    accept_item=_given_header(accept_item, UNSET),
                ),
                ScenarioTagRecord,
            ),
        )
