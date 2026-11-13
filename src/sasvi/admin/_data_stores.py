# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Data-store, transaction-type, triage, routing, and enrichment-field services."""

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, cast

from .._generated.alerts.models.enrichment_field_rep import EnrichmentFieldRep
from .._generated.alerts.models.routing_rule_rep import RoutingRuleRep
from .._generated.alerts.models.triage_definition_rep import TriageDefinitionRep
from .._generated.alerts.types import UNSET as ALERTS_UNSET
from .._generated.datahub.types import UNSET
from .._service_utils import (
    Page,
    bind_many,
    bind_one,
    bind_page,
    paginate,
    paginate_async,
    pythonize,
)
from ..errors import AdminNotFoundError, AdminOperationError
from ..handles import raw_to_python
from ._base import (
    _AdminServiceBase,
    _bind_with_etag,
    _fill_path_id,
    _first_page,
    _given,
    _given_header,
    _resolve_body,
    _TypedInput,
    _update_conflicts,
)
from ._logic_expressions import LogicExpressionInput
from ._records import (
    DataStoreRecord,
    EnrichmentFieldRecord,
    RoutingRuleRecord,
    TransactionTypeRecord,
    TriageDefinitionRecord,
)

if TYPE_CHECKING:
    from ..api import AlertsAPI, DatahubAPI

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class TriageDefinitionInput(_TypedInput):
    """Typed input for creating or replacing an alert triage definition.

    ``None`` fields are left unset so the server applies its defaults.

    Attributes:
        triage_definition_name: Display name (required).
        triage_definition_id: Definition id; filled from the path on
            ``update`` when omitted.
        triage_definition_description: Descriptive text.
        default_sort_field_name: Field the alert list sorts by.
        default_sort_order_code: Sort order for that field.
        default_filter_text: Default filter applied to the alert list.
        column_definitions_json: Column definitions, as raw mappings.
    """

    _rep_class: ClassVar[type[Any]] = TriageDefinitionRep

    triage_definition_name: str
    triage_definition_id: str | None = None
    triage_definition_description: str | None = None
    default_sort_field_name: str | None = None
    default_sort_order_code: str | None = None
    default_filter_text: str | None = None
    column_definitions_json: Sequence[Mapping[str, Any]] | None = None

    def to_payload(self) -> TriageDefinitionRep:
        """Return the generated ``TriageDefinitionRep`` (``None`` fields stay ``UNSET``)."""
        return cast(TriageDefinitionRep, _TypedInput.to_payload(self))


@dataclass(frozen=True, slots=True)
class RoutingRuleInput(_TypedInput):
    """Typed input for creating or replacing an alert routing rule.

    ``None`` fields are left unset so the server applies its defaults.

    Attributes:
        routing_rule_name: Display name (required).
        routing_rule_id: Rule id; filled from the path on ``update`` when
            omitted.
        queue_id: Queue alerts matching the rule are routed to.
        routing_rule_description: Descriptive text.
        user_created_routing_rule_flag: Whether the rule was created by a user.
        routing_rule_priority: Priority relative to other rules.
        routing_rule_status_code: Lifecycle status.
        disjunction_flag: Whether the expressions combine with OR (else AND).
        logic_expressions: The rule's conditions as
            :class:`~sasvi.admin.LogicExpressionInput` values or raw mappings.
    """

    _rep_class: ClassVar[type[Any]] = RoutingRuleRep

    routing_rule_name: str
    routing_rule_id: str | None = None
    queue_id: str | None = None
    routing_rule_description: str | None = None
    user_created_routing_rule_flag: bool | None = None
    routing_rule_priority: int | None = None
    routing_rule_status_code: str | None = None
    disjunction_flag: bool | None = None
    logic_expressions: Sequence[LogicExpressionInput | Mapping[str, Any]] | None = None

    @classmethod
    def _from_wire_value(cls, name: str, value: Any) -> Any:
        if name != "logic_expressions" or not isinstance(value, list):
            return raw_to_python(value)
        # Nested expressions that carry every required field become typed
        # inputs; anything thinner (e.g. no routingRuleId) stays a mapping.
        converted: list[LogicExpressionInput | Mapping[str, Any]] = []
        for item in value:
            plain = raw_to_python(item)
            if isinstance(plain, Mapping) and all(
                plain.get(key) is not None
                for key in ("routingRuleId", "propertyName", "conditionCode")
            ):
                converted.append(LogicExpressionInput.from_record(plain))
            else:
                converted.append(cast(Mapping[str, Any], plain))
        return converted

    def to_payload(self) -> RoutingRuleRep:
        """Return the generated ``RoutingRuleRep`` (``None`` fields stay ``UNSET``)."""
        return cast(RoutingRuleRep, _TypedInput.to_payload(self))


@dataclass(frozen=True, slots=True)
class EnrichmentFieldInput(_TypedInput):
    """Typed input for creating or replacing an alert enrichment field.

    ``None`` fields are left unset so the server applies its defaults.

    Attributes:
        enrichment_field_name: Field name (required).
        enrichment_field_id: Field id; filled from the path on ``update``
            when omitted.
        enrichment_field_header: Column header shown in the alert grid.
        enrichment_field_label: Display label.
        enrichment_field_description: Descriptive text.
        enrichment_field_id_data_type_code: Data type code of the field.
        solution_id: Owning solution id.
    """

    _rep_class: ClassVar[type[Any]] = EnrichmentFieldRep

    enrichment_field_name: str
    enrichment_field_id: str | None = None
    enrichment_field_header: str | None = None
    enrichment_field_label: str | None = None
    enrichment_field_description: str | None = None
    enrichment_field_id_data_type_code: str | None = None
    solution_id: str | None = None

    def to_payload(self) -> EnrichmentFieldRep:
        """Return the generated ``EnrichmentFieldRep`` (``None`` fields stay ``UNSET``)."""
        return cast(EnrichmentFieldRep, _TypedInput.to_payload(self))


def _data_store_path_id(data_store_id: str) -> int:
    """Return a data-store id as the ``int`` the Data Hub facade types it as.

    The Data Hub spec declares the ``dataStoreId`` path parameter as an
    integer, while this service takes the id as a string. The generated
    request builder formats it with ``str()``, so the caller's id reaches the
    URL unchanged; parsing it here would turn a server-side 404 for a bad id
    into a local ``ValueError``.

    Args:
        data_store_id: The caller's data-store id.

    Returns:
        The same value, typed for the facade.
    """
    return cast(int, data_store_id)


class DataStoresService(_AdminServiceBase):
    """Service for listing and inspecting configured data stores."""

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: DatahubAPI

    def list(self, *, include_internal: bool = False) -> builtins.list[DataStoreRecord]:
        """List configured data stores.

        Args:
            include_internal: Whether internal data stores should be included.

        Returns:
            The generated data-store collection payload.
        """
        return cast(
            builtins.list[DataStoreRecord],
            bind_many(
                self._invoke(
                    self._api.get_all_data_stores,
                    include_internal="true" if include_internal else "false",
                ),
                DataStoreRecord,
            ),
        )

    async def list_async(self, *, include_internal: bool = False) -> builtins.list[DataStoreRecord]:
        """Asynchronously list configured data stores.

        Args:
            include_internal: Whether internal data stores should be included.

        Returns:
            The generated data-store collection payload.
        """
        return cast(
            builtins.list[DataStoreRecord],
            bind_many(
                await self._invoke_async(
                    self._api.get_all_data_stores_async,
                    include_internal="true" if include_internal else "false",
                ),
                DataStoreRecord,
            ),
        )

    def get(self, *, data_store_id: str) -> DataStoreRecord | None:
        """Fetch one data store by id, keeping the response ``ETag``.

        Args:
            data_store_id: Data-store identifier.

        Returns:
            The bound data-store record with ``etag`` set, or ``None`` when
            not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # `get` read the plain operation and dropped the headers, so
        # `record.etag` was always None and `update(if_match=)` could not be
        # satisfied through the SDK.
        try:
            response = self._invoke(
                self._api.get_data_store_detailed, data_store_id=_data_store_path_id(data_store_id)
            )
        except AdminNotFoundError:
            # The datahub spec documents no 404 on this GET, so the generated
            # parser raises instead of handing back an error model; the
            # documented contract of `get` is None for a missing record.
            return None
        return cast(DataStoreRecord | None, _bind_with_etag(response, DataStoreRecord))

    async def get_async(self, *, data_store_id: str) -> DataStoreRecord | None:
        """Asynchronously fetch one data store by id, keeping the response ``ETag``.

        Args:
            data_store_id: Data-store identifier.

        Returns:
            The bound data-store record with ``etag`` set, or ``None`` when
            not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        try:
            response = await self._invoke_async(
                self._api.get_data_store_detailed_async,
                data_store_id=_data_store_path_id(data_store_id),
            )
        except AdminNotFoundError:
            return None
        return cast(DataStoreRecord | None, _bind_with_etag(response, DataStoreRecord))

    def get_by_name(self, *, name: str) -> DataStoreRecord | None:
        """Fetch one data store by name.

        Args:
            name: Data-store name.

        Returns:
            The bound data-store record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            DataStoreRecord | None,
            bind_one(
                self._invoke_or_none(self._api.get_data_store_by_name, name=name), DataStoreRecord
            ),
        )

    async def get_by_name_async(self, *, name: str) -> DataStoreRecord | None:
        """Asynchronously fetch one data store by name.

        Args:
            name: Data-store name.

        Returns:
            The bound data-store record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            DataStoreRecord | None,
            bind_one(
                await self._invoke_or_none_async(self._api.get_data_store_by_name_async, name=name),
                DataStoreRecord,
            ),
        )

    def create(self, *, body: Any) -> DataStoreRecord | None:
        """Create a data store from a raw/generated payload.

        Args:
            body: Raw or generated data-store create payload.

        Returns:
            The generated create response payload.
        """
        return cast(
            DataStoreRecord | None,
            bind_one(self._invoke(self._api.create_data_store, body=body), DataStoreRecord),
        )

    async def create_async(self, *, body: Any) -> DataStoreRecord | None:
        """Asynchronously create a data store from a raw/generated payload.

        Args:
            body: Raw or generated data-store create payload.

        Returns:
            The generated create response payload.
        """
        return cast(
            DataStoreRecord | None,
            bind_one(
                await self._invoke_async(self._api.create_data_store_async, body=body),
                DataStoreRecord,
            ),
        )

    def update(
        self,
        *,
        data_store_id: str,
        body: Any,
        if_match: str | None = None,
        force: bool = False,
    ) -> DataStoreRecord | None:
        """Replace a data store by id, guarded by ``If-Match``.

        Pass ``if_match=record.etag`` from the :meth:`get` the edit is based on
        to guard the whole read-modify-write. Without it the data store's
        current ETag is read just before the PUT, which only covers the time
        between those two requests.

        Args:
            data_store_id: Data-store identifier.
            body: Raw or generated replacement payload.
            if_match: ETag the data store must still have, from
                ``DataStoreRecord.etag``.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound data-store record.

        Raises:
            AdminConflictError: When the data store changed since the ETag was
                read (HTTP 412).
            AdminOperationError: When the server rejects the call.
        """
        # This was a blind PUT like the alert-plane updates before
        # No pre-read, a stale caller ETag sent as given, no `force`,
        # and no WARNING. The three sibling services in this file were guarded;
        # data stores were not.
        label = f"data store {data_store_id!r}"
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke(
                self._api.get_data_store_detailed, data_store_id=_data_store_path_id(data_store_id)
            ),
        )
        with _update_conflicts(label):
            return cast(
                DataStoreRecord | None,
                bind_one(
                    self._invoke(
                        self._api.update_data_store,
                        data_store_id=_data_store_path_id(data_store_id),
                        body=body,
                        if_match=_given(precondition, UNSET),
                    ),
                    DataStoreRecord,
                ),
            )

    async def update_async(
        self,
        *,
        data_store_id: str,
        body: Any,
        if_match: str | None = None,
        force: bool = False,
    ) -> DataStoreRecord | None:
        """Asynchronously replace a data store by id, guarded by ``If-Match``.

        Args:
            data_store_id: Data-store identifier.
            body: Raw or generated replacement payload.
            if_match: ETag the data store must still have, from
                ``DataStoreRecord.etag``. Read just before the PUT when omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound data-store record.

        Raises:
            AdminConflictError: As for :meth:`update`.
            AdminOperationError: As for :meth:`update`.
        """
        label = f"data store {data_store_id!r}"
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke_async(
                self._api.get_data_store_detailed_async,
                data_store_id=_data_store_path_id(data_store_id),
            ),
        )
        with _update_conflicts(label):
            return cast(
                DataStoreRecord | None,
                bind_one(
                    await self._invoke_async(
                        self._api.update_data_store_async,
                        data_store_id=_data_store_path_id(data_store_id),
                        body=body,
                        if_match=_given(precondition, UNSET),
                    ),
                    DataStoreRecord,
                ),
            )

    def delete(self, *, data_store_id: str) -> None:
        """Delete a data store by id.

        The SDK runs no referential pre-check; the server refuses a data
        store that is still in use.

        Args:
            data_store_id: Data-store identifier.

        Raises:
            AdminNotFoundError: When no data store has that id (HTTP 404).
            AdminConflictError: When the server reports a conflict (HTTP 409).
            AdminOperationError: When the server refuses the delete for any
                other reason, such as a data store still referenced by an
                entity type (HTTP 400).
        """
        pythonize(
            self._invoke(
                self._api.delete_data_store, data_store_id=_data_store_path_id(data_store_id)
            )
        )

    async def delete_async(self, *, data_store_id: str) -> None:
        """Asynchronously delete a data store by id.

        Args:
            data_store_id: Data-store identifier.

        Raises:
            AdminNotFoundError: As for :meth:`delete`.
            AdminConflictError: As for :meth:`delete`.
            AdminOperationError: As for :meth:`delete`.
        """
        pythonize(
            await self._invoke_async(
                self._api.delete_data_store_async, data_store_id=_data_store_path_id(data_store_id)
            )
        )

    def test_connection(self, *, body: Any) -> object | None:
        """Test a data-store connection definition.

        Args:
            body: Raw or generated connection-test payload.

        Returns:
            The generated test-connection response payload.
        """
        return pythonize(self._invoke(self._api.create_connection_test, body=body))

    async def test_connection_async(self, *, body: Any) -> object | None:
        """Asynchronously test a data-store connection definition.

        Args:
            body: Raw or generated connection-test payload.

        Returns:
            The generated test-connection response payload.
        """
        return pythonize(
            await self._invoke_async(self._api.create_connection_test_async, body=body)
        )

    def repair(self, *, data_store_name: str, body: Any) -> object | None:
        """Run the repair operation for a named data store.

        Args:
            data_store_name: Data-store name.
            body: Raw or generated repair payload.

        Returns:
            The generated repair response payload.
        """
        return pythonize(
            self._invoke(self._api.repair_data_store, data_store_name=data_store_name, body=body)
        )

    async def repair_async(self, *, data_store_name: str, body: Any) -> object | None:
        """Asynchronously run the repair operation for a named data store.

        Args:
            data_store_name: Data-store name.
            body: Raw or generated repair payload.

        Returns:
            The generated repair response payload.
        """
        return pythonize(
            await self._invoke_async(
                self._api.repair_data_store_async, data_store_name=data_store_name, body=body
            )
        )

    def default(self) -> DataStoreRecord | None:
        """Return the default data store configuration.

        Returns:
            The bound default data-store record.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            DataStoreRecord | None,
            bind_one(self._invoke(self._api.get_default_data_store), DataStoreRecord),
        )

    async def default_async(self) -> DataStoreRecord | None:
        """Asynchronously return the default data store configuration.

        Returns:
            The bound default data-store record.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            DataStoreRecord | None,
            bind_one(
                await self._invoke_async(self._api.get_default_data_store_async), DataStoreRecord
            ),
        )

    def supported_database_types(self, *, include_all: bool = False) -> object | None:
        """List supported database types for data stores.

        Args:
            include_all: Whether all database types should be returned.

        Returns:
            The generated supported-database-types payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke(self._api.get_supported_database_types, include_all=include_all)
        )

    async def supported_database_types_async(self, *, include_all: bool = False) -> object | None:
        """Asynchronously list supported database types for data stores.

        Args:
            include_all: Whether all database types should be returned.

        Returns:
            The generated supported-database-types payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_async(
                self._api.get_supported_database_types_async, include_all=include_all
            )
        )

    def credentials(self, *, data_store_id: str) -> object | None:
        """Return the data store's user name and Base64-encoded password.

        The value is a secret. Do not log it, print it, or write it to a
        notebook output; the service grants this read only to administrators
        for that reason.

        Args:
            data_store_id: Data-store identifier.

        Returns:
            A mapping with the user name and the Base64-encoded password, or
            ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke_or_none(
                self._api.get_data_store_credentials,
                data_store_id=_data_store_path_id(data_store_id),
            )
        )

    async def credentials_async(self, *, data_store_id: str) -> object | None:
        """Asynchronously return the data store's user name and Base64-encoded password.

        The value is a secret; see :meth:`credentials`.

        Args:
            data_store_id: Data-store identifier.

        Returns:
            A mapping with the user name and the Base64-encoded password, or
            ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_or_none_async(
                self._api.get_data_store_credentials_async,
                data_store_id=_data_store_path_id(data_store_id),
            )
        )

    def table_names(self, *, data_store_id: str) -> object | None:
        """List table names available in a data store.

        Args:
            data_store_id: Data-store identifier.

        Returns:
            The generated table-name collection payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke(
                self._api.get_table_names, data_store_id=_data_store_path_id(data_store_id)
            )
        )

    async def table_names_async(self, *, data_store_id: str) -> object | None:
        """Asynchronously list table names available in a data store.

        Args:
            data_store_id: Data-store identifier.

        Returns:
            The generated table-name collection payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_async(
                self._api.get_table_names_async, data_store_id=_data_store_path_id(data_store_id)
            )
        )

    def table_details(self, *, data_store_id: str, table_name: str) -> object | None:
        """Fetch table metadata for one data-store table.

        Args:
            data_store_id: Data-store identifier.
            table_name: Table name.

        Returns:
            The generated table-details payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke(
                self._api.get_table_details_default_schema,
                data_store_id=_data_store_path_id(data_store_id),
                table_name=table_name,
            )
        )

    async def table_details_async(self, *, data_store_id: str, table_name: str) -> object | None:
        """Asynchronously fetch table metadata for one data-store table.

        Args:
            data_store_id: Data-store identifier.
            table_name: Table name.

        Returns:
            The generated table-details payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_async(
                self._api.get_table_details_default_schema_async,
                data_store_id=_data_store_path_id(data_store_id),
                table_name=table_name,
            )
        )


class TransactionTypesService(_AdminServiceBase):
    """Service for listing configured transaction types."""

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: DatahubAPI

    def list(self) -> builtins.list[TransactionTypeRecord]:
        """List configured transaction types.

        Returns:
            Bound transaction-type records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            builtins.list[TransactionTypeRecord],
            bind_many(self._invoke(self._api.get_all_transaction_types), TransactionTypeRecord),
        )

    async def list_async(self) -> builtins.list[TransactionTypeRecord]:
        """Asynchronously list configured transaction types.

        Returns:
            Bound transaction-type records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            builtins.list[TransactionTypeRecord],
            bind_many(
                await self._invoke_async(self._api.get_all_transaction_types_async),
                TransactionTypeRecord,
            ),
        )

    def get(self, *, transaction_type_id: str) -> TransactionTypeRecord | None:
        """Fetch one transaction type by id.

        Args:
            transaction_type_id: Transaction-type identifier.

        Returns:
            The generated transaction-type payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            TransactionTypeRecord | None,
            bind_one(
                self._invoke_or_none(
                    self._api.get_transaction_type, transaction_type_id=transaction_type_id
                ),
                TransactionTypeRecord,
            ),
        )

    async def get_async(self, *, transaction_type_id: str) -> TransactionTypeRecord | None:
        """Asynchronously fetch one transaction type by id.

        Args:
            transaction_type_id: Transaction-type identifier.

        Returns:
            The generated transaction-type payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            TransactionTypeRecord | None,
            bind_one(
                await self._invoke_or_none_async(
                    self._api.get_transaction_type_async, transaction_type_id=transaction_type_id
                ),
                TransactionTypeRecord,
            ),
        )

    def get_by_name(self, *, name: str) -> TransactionTypeRecord | None:
        """Fetch one transaction type by name.

        Args:
            name: Transaction-type name.

        Returns:
            The generated transaction-type payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            TransactionTypeRecord | None,
            bind_one(
                self._invoke_or_none(self._api.get_transaction_type_by_name, name=name),
                TransactionTypeRecord,
            ),
        )

    async def get_by_name_async(self, *, name: str) -> TransactionTypeRecord | None:
        """Asynchronously fetch one transaction type by name.

        Args:
            name: Transaction-type name.

        Returns:
            The generated transaction-type payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            TransactionTypeRecord | None,
            bind_one(
                await self._invoke_or_none_async(
                    self._api.get_transaction_type_by_name_async, name=name
                ),
                TransactionTypeRecord,
            ),
        )

    def reconstruct(self, *, transaction_type_id: str) -> TransactionTypeRecord | None:
        """Rebuild a transaction type's field metadata from its database table.

        Sends ``POST /admin/transactions/{transactionTypeId}/reconstruct`` with
        no body. The server does not update other services to match, so repair
        anything downstream of Data Hub yourself.

        Args:
            transaction_type_id: The numerical ID of the transaction type.

        Returns:
            The reconstructed transaction type.

        Raises:
            AdminNotFoundError: When no transaction type has that ID.
            AdminOperationError: When the server rejects the call.
        """
        # `reconstruct(body=)` never passed the `transaction_type_id` the
        # operation requires, so every call raised TypeError. The spec says the
        # request body is empty, so the ID replaces the `body` parameter.
        return cast(
            TransactionTypeRecord | None,
            bind_one(
                self._invoke(
                    self._api.reconstruct_transaction, transaction_type_id=transaction_type_id
                ),
                TransactionTypeRecord,
            ),
        )

    async def reconstruct_async(self, *, transaction_type_id: str) -> TransactionTypeRecord | None:
        """Asynchronously rebuild a transaction type's field metadata from its table.

        Sends ``POST /admin/transactions/{transactionTypeId}/reconstruct`` with
        no body. The server does not update other services to match, so repair
        anything downstream of Data Hub yourself.

        Args:
            transaction_type_id: The numerical ID of the transaction type.

        Returns:
            The reconstructed transaction type.

        Raises:
            AdminNotFoundError: When no transaction type has that ID.
            AdminOperationError: When the server rejects the call.
        """
        # `reconstruct(body=)` never passed the `transaction_type_id` the
        # operation requires, so every call raised TypeError. The spec says the
        # request body is empty, so the ID replaces the `body` parameter.
        return cast(
            TransactionTypeRecord | None,
            bind_one(
                await self._invoke_async(
                    self._api.reconstruct_transaction_async, transaction_type_id=transaction_type_id
                ),
                TransactionTypeRecord,
            ),
        )


class TriageDefinitionsService(_AdminServiceBase):
    """Service for listing configured alert triage definitions."""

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
    ) -> builtins.list[TriageDefinitionRecord]:
        """List triage definitions.

        Reads one page. A WARNING is logged when the server reports more
        triage definitions than the page holds and neither ``start`` nor ``limit``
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
            label="triage definitions",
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
    ) -> builtins.list[TriageDefinitionRecord]:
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
            label="triage definitions",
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
    ) -> Page[TriageDefinitionRecord]:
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
                self._api.get_triage_definitions,
                start=start if start is not None else ALERTS_UNSET,
                limit=limit if limit is not None else ALERTS_UNSET,
                sort_by=sort_by if sort_by is not None else ALERTS_UNSET,
                filter_=filter_ if filter_ is not None else ALERTS_UNSET,
                accept_item=_given_header(accept_item, ALERTS_UNSET),
            ),
            TriageDefinitionRecord,
        )

    async def _list_page_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[TriageDefinitionRecord]:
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
                self._api.get_triage_definitions_async,
                start=start if start is not None else ALERTS_UNSET,
                limit=limit if limit is not None else ALERTS_UNSET,
                sort_by=sort_by if sort_by is not None else ALERTS_UNSET,
                filter_=filter_ if filter_ is not None else ALERTS_UNSET,
                accept_item=_given_header(accept_item, ALERTS_UNSET),
            ),
            TriageDefinitionRecord,
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[TriageDefinitionRecord]:
        """List every one of the triage definitions, paging until exhausted.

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
                label="triage definitions",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[TriageDefinitionRecord]:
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

        async def fetch(start: int, limit: int) -> Page[TriageDefinitionRecord]:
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
                label="triage definitions",
            )
        ]

    def get(self, *, triage_definition_id: str) -> TriageDefinitionRecord | None:
        """Fetch one triage definition by id.

        Args:
            triage_definition_id: Triage-definition identifier.

        Returns:
            The generated triage-definition payload, or ``None`` when not found.
        """
        return cast(
            TriageDefinitionRecord | None,
            _bind_with_etag(
                self._invoke(
                    self._api.get_triage_definition_detailed,
                    triage_definition_id=triage_definition_id,
                ),
                TriageDefinitionRecord,
            ),
        )

    async def get_async(self, *, triage_definition_id: str) -> TriageDefinitionRecord | None:
        """Asynchronously fetch one triage definition by id.

        Args:
            triage_definition_id: Triage-definition identifier.

        Returns:
            The bound triage-definition record with ``etag`` set, or ``None``
            when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            TriageDefinitionRecord | None,
            _bind_with_etag(
                await self._invoke_async(
                    self._api.get_triage_definition_detailed_async,
                    triage_definition_id=triage_definition_id,
                ),
                TriageDefinitionRecord,
            ),
        )

    def create(
        self,
        *,
        spec: TriageDefinitionInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> TriageDefinitionRecord | None:
        """Create a triage definition.

        Args:
            spec: Typed triage-definition input.
            body: Advanced escape hatch: a raw or generated
                ``TriageDefinitionRep`` payload sent as is. Mutually
                exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created triage-definition record.

        Raises:
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, or the server rejects the call.
        """
        payload = _resolve_body(spec=spec, body=body, noun="triage definition")
        return cast(
            TriageDefinitionRecord | None,
            bind_one(
                self._invoke(
                    self._api.create_triage_definitions,
                    body=payload,
                    accept_item=_given_header(accept_item, ALERTS_UNSET),
                ),
                TriageDefinitionRecord,
            ),
        )

    async def create_async(
        self,
        *,
        spec: TriageDefinitionInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> TriageDefinitionRecord | None:
        """Asynchronously create a triage definition.

        Args:
            spec: Typed triage-definition input.
            body: Raw or generated ``TriageDefinitionRep`` payload, mutually
                exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created triage-definition record.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        payload = _resolve_body(spec=spec, body=body, noun="triage definition")
        return cast(
            TriageDefinitionRecord | None,
            bind_one(
                await self._invoke_async(
                    self._api.create_triage_definitions_async,
                    body=payload,
                    accept_item=_given_header(accept_item, ALERTS_UNSET),
                ),
                TriageDefinitionRecord,
            ),
        )

    def update(
        self,
        *,
        triage_definition_id: str,
        spec: TriageDefinitionInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> TriageDefinitionRecord | None:
        """Replace a triage definition by id.

        Pass ``if_match=record.etag`` from the :meth:`get` the edit is based on
        to guard the whole read-modify-write. Without it the current ETag is
        read just before the PUT, which only covers the time between those two
        requests. Whether the tenant honours ``If-Match`` on this route is not
        yet verified live.

        Args:
            triage_definition_id: Triage-definition identifier. Filled into
                ``spec.triage_definition_id`` when the spec leaves it empty.
            spec: Typed replacement.
            body: Advanced escape hatch: a raw or generated
                ``TriageDefinitionRep`` payload sent as is. Mutually
                exclusive with ``spec``.
            if_match: ETag the triage definition must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated triage-definition record.

        Raises:
            AdminConflictError: When the triage definition changed since the ETag was read
                (HTTP 412).
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec carries a different id, or the server rejects
                the call.
        """
        payload = _resolve_body(
            spec=_fill_path_id(spec, field="triage_definition_id", value=triage_definition_id),
            body=body,
            noun="triage definition",
        )
        label = f"triage definition {triage_definition_id!r}"
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke(
                self._api.get_triage_definition_detailed, triage_definition_id=triage_definition_id
            ),
        )
        with _update_conflicts(label):
            return cast(
                TriageDefinitionRecord | None,
                bind_one(
                    self._invoke(
                        self._api.update_triage_definitions,
                        triage_definition_id=triage_definition_id,
                        body=payload,
                        if_match=_given(precondition, ALERTS_UNSET),
                    ),
                    TriageDefinitionRecord,
                ),
            )

    async def update_async(
        self,
        *,
        triage_definition_id: str,
        spec: TriageDefinitionInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> TriageDefinitionRecord | None:
        """Asynchronously replace a triage definition by id.

        Args:
            triage_definition_id: Triage-definition identifier.
            spec: Typed replacement.
            body: Raw or generated ``TriageDefinitionRep`` payload, mutually
                exclusive with ``spec``.
            if_match: ETag the triage definition must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated triage-definition record.

        Raises:
            AdminConflictError: When the triage definition changed since the ETag was read
                (HTTP 412).
            AdminOperationError: As for :meth:`update`.
        """
        payload = _resolve_body(
            spec=_fill_path_id(spec, field="triage_definition_id", value=triage_definition_id),
            body=body,
            noun="triage definition",
        )
        label = f"triage definition {triage_definition_id!r}"
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke_async(
                self._api.get_triage_definition_detailed_async,
                triage_definition_id=triage_definition_id,
            ),
        )
        with _update_conflicts(label):
            return cast(
                TriageDefinitionRecord | None,
                bind_one(
                    await self._invoke_async(
                        self._api.update_triage_definitions_async,
                        triage_definition_id=triage_definition_id,
                        body=payload,
                        if_match=_given(precondition, ALERTS_UNSET),
                    ),
                    TriageDefinitionRecord,
                ),
            )


class RoutingRulesService(_AdminServiceBase):
    """Service for listing configured alert routing rules."""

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
    ) -> builtins.list[RoutingRuleRecord]:
        """List routing rules.

        Reads one page. A WARNING is logged when the server reports more
        routing rules than the page holds and neither ``start`` nor ``limit``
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
            label="routing rules",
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
    ) -> builtins.list[RoutingRuleRecord]:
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
            label="routing rules",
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
    ) -> Page[RoutingRuleRecord]:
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
                self._api.get_collection_routing_rules,
                start=start if start is not None else ALERTS_UNSET,
                limit=limit if limit is not None else ALERTS_UNSET,
                sort_by=sort_by if sort_by is not None else ALERTS_UNSET,
                filter_=filter_ if filter_ is not None else ALERTS_UNSET,
                accept_item=_given_header(accept_item, ALERTS_UNSET),
            ),
            RoutingRuleRecord,
        )

    async def _list_page_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[RoutingRuleRecord]:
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
                self._api.get_collection_routing_rules_async,
                start=start if start is not None else ALERTS_UNSET,
                limit=limit if limit is not None else ALERTS_UNSET,
                sort_by=sort_by if sort_by is not None else ALERTS_UNSET,
                filter_=filter_ if filter_ is not None else ALERTS_UNSET,
                accept_item=_given_header(accept_item, ALERTS_UNSET),
            ),
            RoutingRuleRecord,
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[RoutingRuleRecord]:
        """List every one of the routing rules, paging until exhausted.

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
                label="routing rules",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[RoutingRuleRecord]:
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

        async def fetch(start: int, limit: int) -> Page[RoutingRuleRecord]:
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
                label="routing rules",
            )
        ]

    def get(self, *, routing_rule_id: str) -> RoutingRuleRecord | None:
        """Fetch one routing rule by id.

        Args:
            routing_rule_id: Routing-rule identifier.

        Returns:
            The generated routing-rule payload, or ``None`` when not found.
        """
        return cast(
            RoutingRuleRecord | None,
            _bind_with_etag(
                self._invoke(self._api.get_routing_rule_detailed, routing_rule_id=routing_rule_id),
                RoutingRuleRecord,
            ),
        )

    async def get_async(self, *, routing_rule_id: str) -> RoutingRuleRecord | None:
        """Asynchronously fetch one routing rule by id.

        Args:
            routing_rule_id: Routing-rule identifier.

        Returns:
            The bound routing-rule record with ``etag`` set, or ``None`` when
            not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            RoutingRuleRecord | None,
            _bind_with_etag(
                await self._invoke_async(
                    self._api.get_routing_rule_detailed_async, routing_rule_id=routing_rule_id
                ),
                RoutingRuleRecord,
            ),
        )

    def create(
        self,
        *,
        spec: RoutingRuleInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> RoutingRuleRecord | None:
        """Create a routing rule.

        Args:
            spec: Typed routing-rule input.
            body: Advanced escape hatch: a raw or generated ``RoutingRuleRep``
                payload sent as is. Mutually exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created routing-rule record.

        Raises:
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, or the server rejects the call.
        """
        payload = _resolve_body(spec=spec, body=body, noun="routing rule")
        return cast(
            RoutingRuleRecord | None,
            bind_one(
                self._invoke(
                    self._api.create_routing_rules,
                    body=payload,
                    accept_item=_given_header(accept_item, ALERTS_UNSET),
                ),
                RoutingRuleRecord,
            ),
        )

    async def create_async(
        self,
        *,
        spec: RoutingRuleInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> RoutingRuleRecord | None:
        """Asynchronously create a routing rule.

        Args:
            spec: Typed routing-rule input.
            body: Raw or generated ``RoutingRuleRep`` payload, mutually
                exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created routing-rule record.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        payload = _resolve_body(spec=spec, body=body, noun="routing rule")
        return cast(
            RoutingRuleRecord | None,
            bind_one(
                await self._invoke_async(
                    self._api.create_routing_rules_async,
                    body=payload,
                    accept_item=_given_header(accept_item, ALERTS_UNSET),
                ),
                RoutingRuleRecord,
            ),
        )

    def update(
        self,
        *,
        routing_rule_id: str,
        spec: RoutingRuleInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> RoutingRuleRecord | None:
        """Replace a routing rule by id.

        Pass ``if_match=record.etag`` from the :meth:`get` the edit is based on
        to guard the whole read-modify-write. Without it the current ETag is
        read just before the PUT, which only covers the time between those two
        requests. Whether the tenant honours ``If-Match`` on this route is not
        yet verified live.

        Args:
            routing_rule_id: Routing-rule identifier. Filled into
                ``spec.routing_rule_id`` when the spec leaves it empty.
            spec: Typed replacement.
            body: Advanced escape hatch: a raw or generated ``RoutingRuleRep``
                payload sent as is. Mutually exclusive with ``spec``.
            if_match: ETag the routing rule must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated routing-rule record.

        Raises:
            AdminConflictError: When the routing rule changed since the ETag was read
                (HTTP 412).
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec carries a different id, or the server rejects
                the call.
        """
        payload = _resolve_body(
            spec=_fill_path_id(spec, field="routing_rule_id", value=routing_rule_id),
            body=body,
            noun="routing rule",
        )
        label = f"routing rule {routing_rule_id!r}"
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke(
                self._api.get_routing_rule_detailed, routing_rule_id=routing_rule_id
            ),
        )
        with _update_conflicts(label):
            return cast(
                RoutingRuleRecord | None,
                bind_one(
                    self._invoke(
                        self._api.update_routing_rules,
                        routing_rule_id=routing_rule_id,
                        body=payload,
                        if_match=_given(precondition, ALERTS_UNSET),
                    ),
                    RoutingRuleRecord,
                ),
            )

    async def update_async(
        self,
        *,
        routing_rule_id: str,
        spec: RoutingRuleInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> RoutingRuleRecord | None:
        """Asynchronously replace a routing rule by id.

        Args:
            routing_rule_id: Routing-rule identifier.
            spec: Typed replacement.
            body: Raw or generated ``RoutingRuleRep`` payload, mutually
                exclusive with ``spec``.
            if_match: ETag the routing rule must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated routing-rule record.

        Raises:
            AdminConflictError: When the routing rule changed since the ETag was read
                (HTTP 412).
            AdminOperationError: As for :meth:`update`.
        """
        payload = _resolve_body(
            spec=_fill_path_id(spec, field="routing_rule_id", value=routing_rule_id),
            body=body,
            noun="routing rule",
        )
        label = f"routing rule {routing_rule_id!r}"
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke_async(
                self._api.get_routing_rule_detailed_async, routing_rule_id=routing_rule_id
            ),
        )
        with _update_conflicts(label):
            return cast(
                RoutingRuleRecord | None,
                bind_one(
                    await self._invoke_async(
                        self._api.update_routing_rules_async,
                        routing_rule_id=routing_rule_id,
                        body=payload,
                        if_match=_given(precondition, ALERTS_UNSET),
                    ),
                    RoutingRuleRecord,
                ),
            )


class EnrichmentFieldsService(_AdminServiceBase):
    """Service for listing configured alert enrichment fields."""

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
    ) -> builtins.list[EnrichmentFieldRecord]:
        """List enrichment fields.

        Reads one page. A WARNING is logged when the server reports more
        enrichment fields than the page holds and neither ``start`` nor ``limit``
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
            label="enrichment fields",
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
    ) -> builtins.list[EnrichmentFieldRecord]:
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
            label="enrichment fields",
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
    ) -> Page[EnrichmentFieldRecord]:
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
                self._api.get_enrichment_fields,
                start=start if start is not None else ALERTS_UNSET,
                limit=limit if limit is not None else ALERTS_UNSET,
                sort_by=sort_by if sort_by is not None else ALERTS_UNSET,
                filter_=filter_ if filter_ is not None else ALERTS_UNSET,
                accept_item=_given_header(accept_item, ALERTS_UNSET),
            ),
            EnrichmentFieldRecord,
        )

    async def _list_page_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[EnrichmentFieldRecord]:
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
                self._api.get_enrichment_fields_async,
                start=start if start is not None else ALERTS_UNSET,
                limit=limit if limit is not None else ALERTS_UNSET,
                sort_by=sort_by if sort_by is not None else ALERTS_UNSET,
                filter_=filter_ if filter_ is not None else ALERTS_UNSET,
                accept_item=_given_header(accept_item, ALERTS_UNSET),
            ),
            EnrichmentFieldRecord,
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[EnrichmentFieldRecord]:
        """List every one of the enrichment fields, paging until exhausted.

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
                label="enrichment fields",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[EnrichmentFieldRecord]:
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

        async def fetch(start: int, limit: int) -> Page[EnrichmentFieldRecord]:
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
                label="enrichment fields",
            )
        ]

    def get(self, *, enrichment_field_id: str) -> EnrichmentFieldRecord | None:
        """Fetch one enrichment field by id.

        Args:
            enrichment_field_id: Enrichment-field identifier.

        Returns:
            The generated enrichment-field payload, or ``None`` when not found.
        """
        return cast(
            EnrichmentFieldRecord | None,
            _bind_with_etag(
                self._invoke(
                    self._api.get_enrichment_field_detailed, enrichment_field_id=enrichment_field_id
                ),
                EnrichmentFieldRecord,
            ),
        )

    async def get_async(self, *, enrichment_field_id: str) -> EnrichmentFieldRecord | None:
        """Asynchronously fetch one enrichment field by id.

        Args:
            enrichment_field_id: Enrichment-field identifier.

        Returns:
            The bound enrichment-field record with ``etag`` set, or ``None``
            when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            EnrichmentFieldRecord | None,
            _bind_with_etag(
                await self._invoke_async(
                    self._api.get_enrichment_field_detailed_async,
                    enrichment_field_id=enrichment_field_id,
                ),
                EnrichmentFieldRecord,
            ),
        )

    def create(
        self,
        *,
        spec: EnrichmentFieldInput | None = None,
        body: Any | None = None,
    ) -> EnrichmentFieldRecord | None:
        """Create an enrichment field.

        Args:
            spec: Typed enrichment-field input.
            body: Advanced escape hatch: a raw or generated
                ``EnrichmentFieldRep`` payload sent as is. Mutually exclusive
                with ``spec``.

        Returns:
            The created enrichment-field record.

        Raises:
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, or the server rejects the call.
        """
        payload = _resolve_body(spec=spec, body=body, noun="enrichment field")
        return cast(
            EnrichmentFieldRecord | None,
            bind_one(
                self._invoke(self._api.create_enrichment_field, body=payload), EnrichmentFieldRecord
            ),
        )

    async def create_async(
        self,
        *,
        spec: EnrichmentFieldInput | None = None,
        body: Any | None = None,
    ) -> EnrichmentFieldRecord | None:
        """Asynchronously create an enrichment field.

        Args:
            spec: Typed enrichment-field input.
            body: Raw or generated ``EnrichmentFieldRep`` payload, mutually
                exclusive with ``spec``.

        Returns:
            The created enrichment-field record.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        payload = _resolve_body(spec=spec, body=body, noun="enrichment field")
        return cast(
            EnrichmentFieldRecord | None,
            bind_one(
                await self._invoke_async(self._api.create_enrichment_field_async, body=payload),
                EnrichmentFieldRecord,
            ),
        )

    def update(
        self,
        *,
        enrichment_field_id: str,
        spec: EnrichmentFieldInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> EnrichmentFieldRecord | None:
        """Replace an enrichment field by id.

        Pass ``if_match=record.etag`` from the :meth:`get` the edit is based on
        to guard the whole read-modify-write. Without it the current ETag is
        read just before the PUT, which only covers the time between those two
        requests. Whether the tenant honours ``If-Match`` on this route is not
        yet verified live.

        Args:
            enrichment_field_id: Enrichment-field identifier. Filled into
                ``spec.enrichment_field_id`` when the spec leaves it empty.
            spec: Typed replacement.
            body: Advanced escape hatch: a raw or generated
                ``EnrichmentFieldRep`` payload sent as is. Mutually exclusive
                with ``spec``.
            if_match: ETag the enrichment field must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated enrichment-field record.

        Raises:
            AdminConflictError: When the enrichment field changed since the ETag was read
                (HTTP 412).
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec carries a different id, or the server rejects
                the call.
        """
        payload = _resolve_body(
            spec=_fill_path_id(spec, field="enrichment_field_id", value=enrichment_field_id),
            body=body,
            noun="enrichment field",
        )
        label = f"enrichment field {enrichment_field_id!r}"
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke(
                self._api.get_enrichment_field_detailed, enrichment_field_id=enrichment_field_id
            ),
        )
        with _update_conflicts(label):
            return cast(
                EnrichmentFieldRecord | None,
                bind_one(
                    self._invoke(
                        self._api.update_enrichment_fields,
                        enrichment_field_id=enrichment_field_id,
                        body=payload,
                        if_match=_given(precondition, ALERTS_UNSET),
                    ),
                    EnrichmentFieldRecord,
                ),
            )

    async def update_async(
        self,
        *,
        enrichment_field_id: str,
        spec: EnrichmentFieldInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> EnrichmentFieldRecord | None:
        """Asynchronously replace an enrichment field by id.

        Args:
            enrichment_field_id: Enrichment-field identifier.
            spec: Typed replacement.
            body: Raw or generated ``EnrichmentFieldRep`` payload, mutually
                exclusive with ``spec``.
            if_match: ETag the enrichment field must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated enrichment-field record.

        Raises:
            AdminConflictError: When the enrichment field changed since the ETag was read
                (HTTP 412).
            AdminOperationError: As for :meth:`update`.
        """
        payload = _resolve_body(
            spec=_fill_path_id(spec, field="enrichment_field_id", value=enrichment_field_id),
            body=body,
            noun="enrichment field",
        )
        label = f"enrichment field {enrichment_field_id!r}"
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke_async(
                self._api.get_enrichment_field_detailed_async,
                enrichment_field_id=enrichment_field_id,
            ),
        )
        with _update_conflicts(label):
            return cast(
                EnrichmentFieldRecord | None,
                bind_one(
                    await self._invoke_async(
                        self._api.update_enrichment_fields_async,
                        enrichment_field_id=enrichment_field_id,
                        body=payload,
                        if_match=_given(precondition, ALERTS_UNSET),
                    ),
                    EnrichmentFieldRecord,
                ),
            )
