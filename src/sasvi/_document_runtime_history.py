# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Version and action history of a bound top-level document.

Reads the document's version summaries, one historical version, the extra
history entries of a version, the action history, and one field's value at a
past version. Every operation is a read; none of them changes the snapshot.
"""

from __future__ import annotations

from typing import cast

from ._document_runtime_state import DocumentRuntimeState
from ._generated.datahub.models.action import Action
from ._generated.datahub.models.action_summary import ActionSummary
from ._generated.datahub.models.field_value import FieldValue
from ._generated.datahub.models.historyinfo import Historyinfo
from ._generated.datahub.models.version import Version
from ._generated.datahub.models.version_summary import VersionSummary
from ._generated.datahub.types import UNSET, Unset
from ._service_utils import Page, collection_items, server_count
from .errors import ensure_datahub_success


class DocumentHistoryOperations(DocumentRuntimeState):
    """History reads of a bound top-level document."""

    def list_versions(
        self,
        *,
        start: int = 0,
        limit: int = 40,
        sort_by: str | None = None,
        include_display_label: bool = True,
    ) -> Page[VersionSummary]:
        """List one page of the document's version history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.
            sort_by: Optional ``<field>:ascending|descending`` sort; the server
                default (newest first) applies when omitted.
            include_display_label: Whether to include each version's display label.

        Returns:
            One page of generated version-summary payloads, carrying the Data
            Hub's own count when it sent one.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_version_history_summary_document(
                object_type_name=self.document_type,
                document_id=self.document_id,
                start=start,
                limit=limit,
                # The generated default is the spec's placeholder text
                # "{field name of the document's version field}:descending";
                # sent literally it 400s, so omit the parameter unless the caller
                # chose a real sort.
                sort_by=sort_by if sort_by is not None else UNSET,
                include_display_label=include_display_label,
            ),
            missing_is_none=True,
        )
        raw = collection_items(result)
        return Page(
            items=cast(list[VersionSummary], raw),
            total=server_count(result),
            consumed=len(raw),
        )

    async def list_versions_async(
        self,
        *,
        start: int = 0,
        limit: int = 40,
        sort_by: str | None = None,
        include_display_label: bool = True,
    ) -> Page[VersionSummary]:
        """Asynchronously list one page of the document's version history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.
            sort_by: Optional ``<field>:ascending|descending`` sort.
            include_display_label: Whether to include each version's display label.

        Returns:
            One page of generated version-summary payloads, carrying the Data
            Hub's own count when it sent one.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_version_history_summary_document_async(
                object_type_name=self.document_type,
                document_id=self.document_id,
                start=start,
                limit=limit,
                # See list_versions.
                sort_by=sort_by if sort_by is not None else UNSET,
                include_display_label=include_display_label,
            ),
            missing_is_none=True,
        )
        raw = collection_items(result)
        return Page(
            items=cast(list[VersionSummary], raw),
            total=server_count(result),
            consumed=len(raw),
        )

    def get_version(
        self,
        *,
        version: str,
        changed_only: bool = False,
        include_display_label: bool = True,
    ) -> Version | None:
        """Fetch one historical version of the document with its field values.

        Args:
            version: Version identifier as reported by :meth:`list_versions`.
            changed_only: Whether to return only the fields that changed.
            include_display_label: Whether to include the display label.

        Returns:
            The generated version payload, or ``None`` when the version does
            not exist.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_version_history_document(
                object_type_name=self.document_type,
                document_id=self.document_id,
                version=version,
                changed_only=changed_only,
                include_display_label=include_display_label,
            ),
            missing_is_none=True,
        )
        return cast(Version | None, result)

    async def get_version_async(
        self,
        *,
        version: str,
        changed_only: bool = False,
        include_display_label: bool = True,
    ) -> Version | None:
        """Asynchronously fetch one historical version of the document.

        Args:
            version: Version identifier as reported by :meth:`list_versions`.
            changed_only: Whether to return only the fields that changed.
            include_display_label: Whether to include the display label.

        Returns:
            The generated version payload, or ``None`` when the version does
            not exist.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_version_history_document_async(
                object_type_name=self.document_type,
                document_id=self.document_id,
                version=version,
                changed_only=changed_only,
                include_display_label=include_display_label,
            ),
            missing_is_none=True,
        )
        return cast(Version | None, result)

    def list_version_history_info(
        self,
        *,
        version: str,
        start: int = 0,
        limit: int = 40,
        sort_by: str | None = None,
    ) -> list[Historyinfo]:
        """List the additional history entries recorded for one version.

        Args:
            version: Version identifier as reported by :meth:`list_versions`.
            start: Zero-based page offset.
            limit: Maximum number of entries to return.
            sort_by: Optional ``<field>:ascending|descending`` sort.

        Returns:
            Generated history-info payloads; empty when the version has none.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_version_additional_history_document(
                object_type_name=self.document_type,
                document_id=self.document_id,
                version=version,
                start=start,
                limit=limit,
                sort_by=sort_by if sort_by is not None else UNSET,
            ),
            missing_is_none=True,
        )
        return cast(list[Historyinfo], collection_items(result))

    async def list_version_history_info_async(
        self,
        *,
        version: str,
        start: int = 0,
        limit: int = 40,
        sort_by: str | None = None,
    ) -> list[Historyinfo]:
        """Asynchronously list the additional history entries for one version.

        Args:
            version: Version identifier as reported by :meth:`list_versions`.
            start: Zero-based page offset.
            limit: Maximum number of entries to return.
            sort_by: Optional ``<field>:ascending|descending`` sort.

        Returns:
            Generated history-info payloads; empty when the version has none.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_version_additional_history_document_async(
                object_type_name=self.document_type,
                document_id=self.document_id,
                version=version,
                start=start,
                limit=limit,
                sort_by=sort_by if sort_by is not None else UNSET,
            ),
            missing_is_none=True,
        )
        return cast(list[Historyinfo], collection_items(result))

    def list_actions(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        sort_by: str = "createdAt:descending",
        action_type: str | Unset = UNSET,
    ) -> Page[ActionSummary]:
        """List one page of the document's action history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            sort_by: ``<field>:ascending|descending`` sort expression.
            action_type: Pipe-joined ``actionType`` filter already validated by
                the caller, or ``UNSET`` for no filter.

        Returns:
            One page of generated action-summary payloads, carrying the Data
            Hub's own count when it sent one.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_action_history_summary_document(
                object_type_name=self.document_type,
                document_id=self.document_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                action_type=action_type,
            ),
            missing_is_none=True,
        )
        raw = collection_items(result)
        return Page(
            items=cast(list[ActionSummary], raw),
            total=server_count(result),
            consumed=len(raw),
        )

    async def list_actions_async(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        sort_by: str = "createdAt:descending",
        action_type: str | Unset = UNSET,
    ) -> Page[ActionSummary]:
        """Asynchronously list one page of the document's action history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            sort_by: ``<field>:ascending|descending`` sort expression.
            action_type: Pipe-joined ``actionType`` filter already validated by
                the caller, or ``UNSET`` for no filter.

        Returns:
            One page of generated action-summary payloads, carrying the Data
            Hub's own count when it sent one.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_action_history_summary_document_async(
                object_type_name=self.document_type,
                document_id=self.document_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                action_type=action_type,
            ),
            missing_is_none=True,
        )
        raw = collection_items(result)
        return Page(
            items=cast(list[ActionSummary], raw),
            total=server_count(result),
            consumed=len(raw),
        )

    def get_action(self, *, action_id: str, table_limit: int = 10) -> Action | None:
        """Fetch one action-history entry with its detail blocks.

        Args:
            action_id: Action identifier as reported by :meth:`list_actions`.
            table_limit: Maximum rows per detail table.

        Returns:
            The generated action payload, or ``None`` when it does not exist.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_action_history_document(
                object_type_name=self.document_type,
                document_id=self.document_id,
                action_id=action_id,
                table_limit=table_limit,
            ),
            missing_is_none=True,
        )
        return cast(Action | None, result)

    async def get_action_async(self, *, action_id: str, table_limit: int = 10) -> Action | None:
        """Asynchronously fetch one action-history entry with its detail blocks.

        Args:
            action_id: Action identifier as reported by :meth:`list_actions`.
            table_limit: Maximum rows per detail table.

        Returns:
            The generated action payload, or ``None`` when it does not exist.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_action_history_document_async(
                object_type_name=self.document_type,
                document_id=self.document_id,
                action_id=action_id,
                table_limit=table_limit,
            ),
            missing_is_none=True,
        )
        return cast(Action | None, result)

    def field_history(self, *, field_name: str, version: int) -> FieldValue | None:
        """Fetch one field value from a historical document version.

        Args:
            field_name: VI field name to inspect.
            version: Historical version number.

        Returns:
            The generated field-history payload, or ``None`` when the version
            or field does not exist.
        """
        return ensure_datahub_success(
            self.datahub_api.get_document_field_value_history(
                object_type_name=self.document_type,
                document_id=self.document_id,
                field_name=field_name,
                version=version,
            ),
            missing_is_none=True,
        )

    async def field_history_async(self, *, field_name: str, version: int) -> FieldValue | None:
        """Asynchronously fetch one field value from a historical document version.

        Args:
            field_name: VI field name to inspect.
            version: Historical version number.

        Returns:
            The generated field-history payload, or ``None`` when the version
            or field does not exist.
        """
        return ensure_datahub_success(
            await self.datahub_api.get_document_field_value_history_async(
                object_type_name=self.document_type,
                document_id=self.document_id,
                field_name=field_name,
                version=version,
            ),
            missing_is_none=True,
        )
