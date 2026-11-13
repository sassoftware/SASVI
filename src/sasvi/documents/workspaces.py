# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Workspace sheet handles and their node/relationship wrappers.

Provides the :class:`WorkspaceHandle` facade over a document's workspace sheet
together with the :class:`WorkspaceNode` and :class:`WorkspaceRelationship`
handles and the manager objects that create, style, and lay out them.
"""

from __future__ import annotations

import builtins
import json
import logging
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, cast

from .._document_runtime import DocumentRuntime, DocumentRuntimeError
from .._document_runtime_sheets import SYNTHESIZED_IDS_KEY
from .._typing import JsonObject
from ..handles import RawBackedHandle, raw_bool, raw_get, raw_int, raw_str
from ._payloads import _clone_data, _normalize_position
from .helpers import (
    _autosave_disabled_message,
    _copy_sheets_from,
    _copy_sheets_from_async,
    _normalize_workspace_node_changes,
    _normalize_workspace_relationship_changes,
)
from .insights import SheetHandle

if TYPE_CHECKING:
    from .collections import Document

logger = logging.getLogger(__name__)

#: Resolves ``(entity_type_name, document_id)`` to a bound document.
DocumentLookup = Callable[[str, str], "Document | None"]


class WorkspaceNode(RawBackedHandle):
    """Bound handle for one node inside a bound workspace.

    Args:
        owner: Bound workspace handle that owns the node.
        payload: Raw workspace-node payload.
    """

    _raw_attr = "_payload"

    def __init__(self, owner: WorkspaceHandle, payload: dict[str, Any]) -> None:
        """Bind the node to its owning workspace and a copy of the node payload."""
        object.__setattr__(self, "_owner", owner)
        object.__setattr__(self, "_payload", _clone_data(payload))

    def __repr__(self) -> str:
        """Return a debug representation with the node's id and label."""
        return f"WorkspaceNode(id={self.id!r}, label={self.label!r})"

    def __setattr__(self, name: str, value: Any) -> None:
        """Block public attribute writes, steering callers to :meth:`update`/:meth:`style`.

        Raises:
            AttributeError: When assigning to any non-private attribute, since
                node edits must go through :meth:`update` or :meth:`style`.
        """
        if name.startswith("_"):
            object.__setattr__(self, name, value)
            return
        raise AttributeError(
            _autosave_disabled_message(
                owner_name=self.__class__.__name__,
                field_name=name,
                explicit_hint=f"update({name}=...) or style(...)",
            )
        )

    @property
    def id(self) -> str | None:
        """Identifier of the node within the workspace, if assigned."""
        return raw_str(self.raw, "id")

    @property
    def entity_type_name(self) -> str | None:
        """VI entity type of the document this node represents, if known."""
        payload = cast(dict[str, Any], self.raw)
        entity_type_name = payload.get("entityTypeName")
        if isinstance(entity_type_name, str):
            return entity_type_name
        type_name = payload.get("type")
        if isinstance(type_name, str):
            return type_name
        return None

    @property
    def document_id(self) -> str | None:
        """Identifier of the document this node references, if resolvable."""
        payload = cast(dict[str, Any], self.raw)
        document_id = payload.get("documentId")
        if isinstance(document_id, str):
            return document_id
        node_id = payload.get("id")
        if isinstance(node_id, str) and "~" in node_id:
            return node_id.split("~", 1)[1]
        return None

    @property
    def label(self) -> str | None:
        """Display label of the node, preferring a user-defined override."""
        return raw_str(self.raw, "userDefinedLabel", "user_defined_label", "label")

    @property
    def position(self) -> JsonObject | None:
        """Canvas position of the node as an ``{"x", "y"}`` mapping, if placed."""
        payload = cast(dict[str, Any], self.raw)
        if "x" in payload or "y" in payload:
            return {"x": payload.get("x"), "y": payload.get("y")}
        return cast(JsonObject | None, payload.get("position"))

    @property
    def node_shape(self) -> str | None:
        """Shape used to render the node (for example ``"circle"``), if styled."""
        return raw_str(self.raw, "nodeShape", "node_shape", "shape")

    @property
    def border_color(self) -> str | None:
        """Border color of the node, if styled."""
        return raw_str(self.raw, "borderColor", "border_color")

    @property
    def border_width(self) -> int | float | None:
        """Border width of the node, if styled."""
        return cast(int | float | None, raw_get(self.raw, "borderWidth", "border_width"))

    @property
    def color(self) -> str | None:
        """Fill color of the node, if styled."""
        return raw_str(self.raw, "color")

    @property
    def scale(self) -> int | float | None:
        """Size-scaling factor applied to the node, if styled."""
        return cast(int | float | None, raw_get(self.raw, "scale"))

    @property
    def payload(self) -> JsonObject:
        """A mutable deep copy of the raw node payload."""
        return cast(
            JsonObject,
            _clone_data(cast(JsonObject, object.__getattribute__(self, "_payload"))),
        )

    @property
    def document(self) -> Document | None:
        """The bound document this node represents, or ``None`` if unresolvable."""
        return self.get_document()

    def get_document(self) -> Document | None:
        """Resolve the node back to a bound document when possible."""
        owner = cast(WorkspaceHandle, object.__getattribute__(self, "_owner"))
        return owner._document_from_node_payload(self.payload)

    def style(
        self,
        *,
        color: str | None = None,
        border_color: str | None = None,
        border_width: int | float | None = None,
        node_shape: str | None = None,
        scale: int | float | None = None,
    ) -> WorkspaceNode:
        """Convenience helper for common node styling fields.

        Some Visual Investigator versions accept node styling and drop it. The
        write is compared with the node as stored afterwards, and every field
        the server did not keep is named in a WARNING log record.

        Args:
            color: Optional fill color.
            border_color: Optional border color.
            border_width: Optional border width.
            node_shape: Optional node-shape identifier.
            scale: Optional scale multiplier.

        Returns:
            The updated workspace node, as the server stored it.

        Raises:
            DocumentOperationError: If the node has no id or no longer exists.
        """
        changes: dict[str, Any] = {}
        if color is not None:
            changes["color"] = color
        if border_color is not None:
            changes["borderColor"] = border_color
        if border_width is not None:
            changes["borderWidth"] = border_width
        if node_shape is not None:
            changes["nodeShape"] = node_shape
        if scale is not None:
            changes["scale"] = scale
        return self.update(**changes)

    def refresh(self) -> WorkspaceNode:
        """Reload this node from the owning workspace."""
        if self.id is None:
            raise DocumentRuntimeError("WorkspaceNode has no id")
        owner = cast(WorkspaceHandle, object.__getattribute__(self, "_owner"))
        refreshed = owner.nodes.get(node_id=self.id)
        if refreshed is None:
            raise DocumentRuntimeError(f"Workspace node {self.id} was not found")
        object.__setattr__(self, "_payload", refreshed.payload)
        return self

    def update(self, **changes: Any) -> WorkspaceNode:
        """Persist changes to this node and return the refreshed handle.

        Some Visual Investigator versions accept node styling and custom labels
        and drop them. The write is compared with the node as stored afterwards,
        and every field the server did not keep is named in a WARNING log
        record; the returned node reflects what the server stored.

        Args:
            **changes: Raw node payload fields to replace. ``label``,
                ``position``, ``node_shape``, ``border_color`` and
                ``border_width`` are translated to their wire names.

        Returns:
            The updated workspace node, as the server stored it.

        Raises:
            DocumentOperationError: If the node has no id, no longer exists, or
                a change names a field the node does not support.
        """
        if self.id is None:
            raise DocumentRuntimeError("WorkspaceNode has no id")
        owner = cast(WorkspaceHandle, object.__getattribute__(self, "_owner"))
        payload = self.payload
        normalized_changes = _normalize_workspace_node_changes(changes)
        if "userDefinedLabel" in normalized_changes:
            payload.pop("label", None)
        payload.update(normalized_changes)
        payload["id"] = self.id
        owner._update_node(node_id=self.id, held=self.payload, payload=payload)
        refreshed = owner.nodes.get(node_id=self.id)
        if refreshed is None:
            raise DocumentRuntimeError(f"Workspace node {self.id} was not found")
        # The tested server accepts node styling and custom labels and
        # drops them. The call returned a node without the requested values
        # and nothing said the write was lost.
        stored = refreshed.payload
        dropped = sorted(
            key for key, value in normalized_changes.items() if stored.get(key) != value
        )
        if dropped:
            logger.warning(
                "Workspace node %s: the server did not store %s. This Visual "
                "Investigator version drops node styling and custom labels.",
                self.id,
                ", ".join(dropped),
            )
        object.__setattr__(self, "_payload", stored)
        return self

    def to_dict(self) -> JsonObject:
        """Return a normalized JSON-serializable snapshot of the node wrapper."""
        payload = cast(dict[str, Any], self.raw)
        return {
            "id": self.id,
            "entity_type_name": self.entity_type_name,
            "document_id": self.document_id,
            "label": self.label,
            "position": _clone_data(self.position),
            "node_shape": self.node_shape,
            "border_color": self.border_color,
            "border_width": self.border_width,
            "color": self.color,
            "scale": self.scale,
            "visible": raw_bool(payload, "visible"),
            "selected": raw_bool(payload, "selected"),
            "user_added": raw_bool(payload, "userAdded", "user_added"),
            "new": raw_bool(payload, "new"),
        }


class WorkspaceRelationship(RawBackedHandle):
    """Bound handle for one relationship edge inside a workspace.

    Args:
        owner: Bound workspace handle that owns the relationship.
        payload: Raw workspace-relationship payload.
    """

    _raw_attr = "_payload"

    def __init__(self, owner: WorkspaceHandle, payload: dict[str, Any]) -> None:
        """Bind the edge to its owning workspace and a copy of the edge payload."""
        object.__setattr__(self, "_owner", owner)
        object.__setattr__(self, "_payload", _clone_data(payload))

    def __repr__(self) -> str:
        """Return a debug representation with the relationship's id and label."""
        return f"WorkspaceRelationship(id={self.id!r}, label={self.label!r})"

    def __setattr__(self, name: str, value: Any) -> None:
        """Block public attribute writes, steering callers to :meth:`update`.

        Raises:
            AttributeError: When assigning to any non-private attribute, since
                relationship edits must go through :meth:`update`.
        """
        if name.startswith("_"):
            object.__setattr__(self, name, value)
            return
        raise AttributeError(
            _autosave_disabled_message(
                owner_name=self.__class__.__name__,
                field_name=name,
                explicit_hint=f"update({name}=...)",
            )
        )

    @property
    def id(self) -> str | None:
        """Identifier of the relationship edge, if assigned."""
        return raw_str(self.raw, "id")

    @property
    def label(self) -> str | None:
        """Display label of the relationship edge, if set."""
        return raw_str(self.raw, "label")

    @property
    def source_id(self) -> str | None:
        """Identifier of the node the edge originates from, if set."""
        return raw_str(self.raw, "sourceId", "source")

    @property
    def target_id(self) -> str | None:
        """Identifier of the node the edge points to, if set."""
        return raw_str(self.raw, "targetId", "target")

    @property
    def is_custom(self) -> bool:
        """True when this relationship was added through the UI custom-link flow."""
        return bool(raw_get(self.raw, "isCustom", "is_custom", default=False))

    @property
    def styling(self) -> JsonObject:
        """The edge's styling attributes (color, dash, width, arrow, visibility)."""
        payload = cast(dict[str, Any], self.raw)
        result: dict[str, Any] = {}
        for source_key, target_key in (
            ("color", "color"),
            ("dashType", "dash_type"),
            ("width", "width"),
            ("defaultArrowType", "default_arrow_type"),
            ("visible", "visible"),
        ):
            if source_key in payload:
                result[target_key] = _clone_data(payload[source_key])
        return cast(JsonObject, result)

    @property
    def payload(self) -> JsonObject:
        """A mutable deep copy of the raw relationship payload."""
        return cast(
            JsonObject,
            _clone_data(cast(JsonObject, object.__getattribute__(self, "_payload"))),
        )

    def refresh(self) -> WorkspaceRelationship:
        """Reload this relationship from the owning workspace."""
        if self.id is None:
            raise DocumentRuntimeError("WorkspaceRelationship has no id")
        owner = cast(WorkspaceHandle, object.__getattribute__(self, "_owner"))
        refreshed = owner.relationships.get(relationship_id=self.id)
        if refreshed is None:
            raise DocumentRuntimeError(f"Workspace relationship {self.id} was not found")
        object.__setattr__(self, "_payload", refreshed.payload)
        return self

    def update(self, **changes: Any) -> WorkspaceRelationship:
        """Persist changes to this relationship and return the refreshed handle.

        Args:
            **changes: Raw relationship payload fields to replace.

        Returns:
            The updated workspace relationship.
        """
        if self.id is None:
            raise DocumentRuntimeError("WorkspaceRelationship has no id")
        owner = cast(WorkspaceHandle, object.__getattribute__(self, "_owner"))
        payload = self.payload
        payload.update(_normalize_workspace_relationship_changes(changes))
        payload["id"] = self.id
        owner._update_relationship(relationship_id=self.id, held=self.payload, payload=payload)
        refreshed = owner.relationships.get(relationship_id=self.id)
        if refreshed is None:
            raise DocumentRuntimeError(f"Workspace relationship {self.id} was not found")
        object.__setattr__(self, "_payload", refreshed.payload)
        return self

    def to_dict(self) -> JsonObject:
        """Return a normalized JSON-serializable snapshot of the relationship wrapper."""
        payload = cast(dict[str, Any], self.raw)
        return {
            "id": self.id,
            "label": self.label,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "is_custom": self.is_custom,
            "color": raw_str(payload, "color"),
            "dash_type": raw_str(payload, "dashType", "dash_type"),
            "width": cast(int | float | None, raw_get(payload, "width")),
            "default_arrow_type": raw_str(payload, "defaultArrowType", "default_arrow_type"),
            "visible": raw_bool(payload, "visible"),
            "user_added": raw_bool(payload, "userAdded", "user_added"),
            "new": raw_bool(payload, "new"),
            "styling": self.styling,
        }


class WorkspaceNodesManager:
    """Collection helper for workspace nodes.

    Args:
        owner: Bound workspace handle that owns the node collection.
    """

    def __init__(self, owner: WorkspaceHandle) -> None:
        """Bind the manager to the workspace whose nodes it manages."""
        self._owner = owner

    def list(self) -> builtins.list[WorkspaceNode]:
        """List all nodes in the workspace."""
        return [WorkspaceNode(self._owner, payload) for payload in self._owner._nodes_payload()]

    def get(self, *, node_id: str) -> WorkspaceNode | None:
        """Fetch one workspace node by id.

        Args:
            node_id: Workspace node identifier.

        Returns:
            The bound node, or ``None`` when it does not exist.
        """
        for payload in self._owner._nodes_payload():
            if payload.get("id") == node_id:
                return WorkspaceNode(self._owner, payload)
        return None

    def add_entity(
        self,
        *,
        entity_type_name: str,
        document_id: str,
        label: str | None = None,
        position: Any = None,
        color: str | None = None,
        shape: str | None = None,
        node_shape: str | None = None,
        border_color: str | None = None,
        border_width: int | float | None = None,
        scale: int | float | None = None,
        visible: bool | None = None,
        node_id: str | None = None,
        **extra: Any,
    ) -> WorkspaceNode:
        """Add one entity/document node to the workspace graph.

        Args:
            entity_type_name: VI entity type name for the node.
            document_id: Document id for the node.
            label: Optional display label override.
            position: Optional ``(x, y)`` tuple or payload mapping.
            color: Optional node color.
            shape: Optional legacy graph shape field.
            node_shape: Optional explicit node-shape field.
            border_color: Optional border color.
            border_width: Optional border width.
            scale: Optional node scale multiplier.
            visible: Optional visibility flag.
            node_id: Optional custom id for non-network-data workspaces.
            **extra: Additional raw graph payload fields.

        Returns:
            The created workspace node. If the document is already on the
            canvas, its node is updated with the arguments given and returned;
            with no arguments it is returned as it is and nothing is written.

        Raises:
            DocumentOperationError: If a custom ``node_id`` is given for a
                network workspace, an extra field conflicts with the node's
                identity, or the node could not be created.
        """
        if self._owner._uses_network_data():
            canonical_id = f"{entity_type_name}~{document_id}"
            if node_id is not None and node_id != canonical_id:
                raise DocumentRuntimeError(
                    "Workspace network nodes use the canonical VI id format "
                    f"{canonical_id!r}. Custom node ids are not supported."
                )
            existing = self.get(node_id=canonical_id)
            if existing is not None:
                # The existing node was returned and label, position,
                # colour and the other arguments were dropped without a word.
                changes: dict[str, Any] = {
                    key: value
                    for key, value in {
                        "label": label,
                        "position": position,
                        "color": color,
                        "node_shape": node_shape if node_shape is not None else shape,
                        "border_color": border_color,
                        "border_width": border_width,
                        "scale": scale,
                        "visible": visible,
                    }.items()
                    if value is not None
                }
                changes.update(extra)
                if not changes:
                    return existing
                return existing.update(**changes)
            payload: dict[str, Any] = {
                "id": canonical_id,
                "type": entity_type_name,
                "entityTypeName": entity_type_name,
                "documentId": document_id,
            }
            normalized_position = _normalize_position(position) if position is not None else None
            if isinstance(normalized_position, dict):
                x = normalized_position.get("x")
                y = normalized_position.get("y")
                if isinstance(x, int | float):
                    payload["x"] = x
                if isinstance(y, int | float):
                    payload["y"] = y
                payload["userXY"] = True
            if label is not None:
                payload["userDefinedLabel"] = label
            if color is not None:
                payload["color"] = color
            if node_shape is not None:
                payload["nodeShape"] = node_shape
            elif shape is not None:
                payload["nodeShape"] = shape
            if border_color is not None:
                payload["borderColor"] = border_color
            if border_width is not None:
                payload["borderWidth"] = border_width
            if scale is not None:
                payload["scale"] = scale
            if visible is not None:
                payload["visible"] = visible
            # Extra fields could replace the canonical id, type or document
            # id, so the node skipped the canonical-id guard above and a later
            # canonical add for the same document created a duplicate node.
            clashes = sorted(
                key
                for key in ("id", "type", "entityTypeName", "documentId")
                if key in extra and extra[key] != payload[key]
            )
            if clashes:
                raise DocumentRuntimeError(
                    f"Extra node fields {clashes} conflict with the node's identity; "
                    "pass entity_type_name and document_id instead."
                )
            payload.update(extra)
            self._owner._add_node(
                payload,
                document={
                    "type": entity_type_name,
                    "id": document_id,
                    "uniqueId": f"{entity_type_name}#{document_id}",
                },
            )
            created = self.get(node_id=cast(str, payload["id"]))
            if created is None:
                raise DocumentRuntimeError(f"Workspace node {payload['id']} was not created")
            return created
        node_payload: dict[str, Any] = {
            "id": node_id or self._owner._next_graph_id(prefix="node"),
            "type": "entity",
            "entityTypeName": entity_type_name,
            "documentId": document_id,
        }
        if label is not None:
            node_payload["userDefinedLabel"] = label
        if position is not None:
            node_payload["position"] = _normalize_position(position)
        if color is not None:
            node_payload["color"] = color
        if shape is not None:
            node_payload["shape"] = shape
        if node_shape is not None:
            node_payload["nodeShape"] = node_shape
        if border_color is not None:
            node_payload["borderColor"] = border_color
        if border_width is not None:
            node_payload["borderWidth"] = border_width
        if scale is not None:
            node_payload["scale"] = scale
        if visible is not None:
            node_payload["visible"] = visible
        node_payload.update(extra)
        generated = node_id is None and "id" not in extra
        created_id = self._owner._add_node(
            node_payload,
            make_id=(lambda known: _next_free_id("node", known)) if generated else None,
        )
        created = self.get(node_id=created_id)
        if created is None:
            raise DocumentRuntimeError(f"Workspace node {created_id} was not created")
        return created

    def add_document(
        self,
        document: Document,
        *,
        label: str | None = None,
        position: Any = None,
        color: str | None = None,
        shape: str | None = None,
        node_shape: str | None = None,
        border_color: str | None = None,
        border_width: int | float | None = None,
        scale: int | float | None = None,
        visible: bool | None = None,
        **extra: Any,
    ) -> WorkspaceNode:
        """Add an existing bound document as a workspace node.

        Args:
            document: Bound document to add.
            label: Optional display label override.
            position: Optional ``(x, y)`` tuple or payload mapping.
            color: Optional node color.
            shape: Optional legacy graph shape field.
            node_shape: Optional explicit node-shape field.
            border_color: Optional border color.
            border_width: Optional border width.
            scale: Optional node scale multiplier.
            visible: Optional visibility flag.
            **extra: Additional raw node payload fields.

        Returns:
            The created or existing workspace node.
        """
        return self.add_entity(
            entity_type_name=document.document_type,
            document_id=document.document_id,
            label=label,
            position=position,
            color=color,
            shape=shape,
            node_shape=node_shape,
            border_color=border_color,
            border_width=border_width,
            scale=scale,
            visible=visible,
            **extra,
        )

    def add_relationship(
        self,
        *,
        source_id: str,
        target_id: str,
        relationship_id: str | None = None,
        label: str | None = None,
        color: str | None = None,
        visible: bool | None = None,
        **extra: Any,
    ) -> WorkspaceRelationship:
        """Create a workspace relationship between two existing node ids.

        Args:
            source_id: Source node id.
            target_id: Target node id.
            relationship_id: Optional explicit relationship id.
            label: Optional display label.
            color: Optional relationship color.
            visible: Optional visibility flag.
            **extra: Additional raw relationship payload fields.

        Returns:
            The created workspace relationship.
        """
        return cast(
            WorkspaceRelationship,
            self._owner.relationships.add(
                source_id=source_id,
                target_id=target_id,
                relationship_id=relationship_id,
                label=label,
                color=color,
                visible=visible,
                **extra,
            ),
        )

    def remove(self, *, node_id: str) -> None:
        """Remove a node and any connected relationships from the workspace.

        The node, the edges that touch it and its ``documents`` entry are
        removed from the sheet as it is under the document lock, so a node or
        edge a colleague added since this handle was read is kept.

        Args:
            node_id: Workspace node identifier.

        Raises:
            DocumentRuntimeError: If the node is no longer on the sheet.
        """
        self._owner._remove_node(node_id)


class WorkspaceRelationshipsManager:
    """Collection helper for workspace relationships/edges.

    Args:
        owner: Bound workspace handle that owns the relationship collection.
    """

    def __init__(self, owner: WorkspaceHandle) -> None:
        """Bind the manager to the workspace whose relationships it manages."""
        self._owner = owner

    def list(self) -> builtins.list[WorkspaceRelationship]:
        """List all relationships in the workspace."""
        return [
            WorkspaceRelationship(self._owner, payload)
            for payload in self._owner._relationships_payload()
        ]

    def get(self, *, relationship_id: str) -> WorkspaceRelationship | None:
        """Fetch one workspace relationship by id.

        Args:
            relationship_id: Workspace relationship identifier.

        Returns:
            The bound relationship, or ``None`` when it does not exist.
        """
        for payload in self._owner._relationships_payload():
            if payload.get("id") == relationship_id:
                return WorkspaceRelationship(self._owner, payload)
        return None

    def add(
        self,
        *,
        source_id: str,
        target_id: str,
        relationship_id: str | None = None,
        label: str | None = None,
        color: str | None = None,
        dash_type: str | None = None,
        width: int | float | None = None,
        default_arrow_type: str | None = None,
        visible: bool | None = None,
        custom: bool | None = None,
        user_added: bool | None = None,
        **extra: Any,
    ) -> WorkspaceRelationship:
        """Add a relationship edge between two workspace node ids.

        Args:
            source_id: Source node id.
            target_id: Target node id.
            relationship_id: Optional explicit relationship id.
            label: Optional display label.
            color: Optional relationship color.
            dash_type: Optional line dash style such as ``"dotted"``.
            width: Optional rendered link width.
            default_arrow_type: Optional arrow marker type.
            visible: Optional visibility flag.
            custom: Whether to mark the edge as a UI-style custom link.
            user_added: Optional UI flag indicating the edge was user-created.
            **extra: Additional raw relationship payload fields.

        Returns:
            The created workspace relationship.
        """
        payload: dict[str, Any]
        if self._owner._uses_network_data():
            generated_relationship_id = self._owner._next_graph_id(prefix="relationship")
            generated_id = relationship_id or (
                f"custom-link-{source_id}-{target_id}"
                if custom
                else (f"relationship|_|{source_id}|_|{target_id}|_|{generated_relationship_id}")
            )
            payload = {
                "id": generated_id,
                "source": source_id,
                "target": target_id,
                "defaultArrowType": default_arrow_type or "target",
            }
        else:
            payload = {
                "id": relationship_id or self._owner._next_graph_id(prefix="relationship"),
                "sourceId": source_id,
                "targetId": target_id,
            }
            if default_arrow_type is not None:
                payload["defaultArrowType"] = default_arrow_type
        if label is not None:
            payload["label"] = label
        if color is not None:
            payload["color"] = color
        if dash_type is not None:
            payload["dashType"] = dash_type
        if width is not None:
            payload["width"] = width
        if visible is not None:
            payload["visible"] = visible
        if custom is not None:
            payload["isCustom"] = custom
            if custom and "new" not in extra:
                payload["new"] = True
        if user_added is not None:
            payload["userAdded"] = user_added
        elif custom and "userAdded" not in extra:
            payload["userAdded"] = True
        payload.update(extra)
        make_id: Callable[[set[str]], str] | None = None
        if relationship_id is None and "id" not in extra:
            if not self._owner._uses_network_data():

                def make_id(known: set[str]) -> str:
                    return _next_free_id("relationship", known)

            elif not custom:

                def make_id(known: set[str]) -> str:
                    return _next_free_id(
                        "relationship",
                        known,
                        compose=lambda tail: f"relationship|_|{source_id}|_|{target_id}|_|{tail}",
                    )

        created_id = self._owner._add_relationship(payload, make_id=make_id)
        created = self.get(relationship_id=created_id)
        if created is None:
            raise DocumentRuntimeError(f"Workspace relationship {created_id} was not created")
        return created

    def remove(self, *, relationship_id: str) -> None:
        """Remove one workspace relationship by id.

        Args:
            relationship_id: Workspace relationship identifier.

        Raises:
            DocumentRuntimeError: If the relationship is no longer on the sheet.
        """
        self._owner._remove_relationship(relationship_id)


class WorkspaceLayoutManager:
    """Helper for reading and updating a workspace layout payload.

    Args:
        owner: Bound workspace handle that owns the layout payload.
    """

    def __init__(self, owner: WorkspaceHandle) -> None:
        """Bind the manager to the workspace whose layout it manages."""
        self._owner = owner

    def get(self) -> object | None:
        """Return the current layout payload in its most useful Python form."""
        payload = self._owner.payload
        if "layout" in payload:
            return cast(object | None, _clone_data(payload["layout"]))
        network_layout = self._owner._network_layout_payload()
        if network_layout is not None:
            return cast(object | None, network_layout)
        raw_layout = payload.get("jsonLayout")
        if isinstance(raw_layout, str):
            try:
                return cast(object | None, json.loads(raw_layout))
            except ValueError:
                return cast(object | None, raw_layout)
        return cast(object | None, _clone_data(raw_layout))

    def set(self, layout: object) -> WorkspaceHandle:
        """Persist a replacement layout payload and return the workspace.

        Args:
            layout: Raw layout payload or layout string accepted by the worksheet.

        Returns:
            The updated workspace handle.
        """
        self._owner._set_layout(layout)
        return self._owner


class WorkspaceHandle(SheetHandle):
    """Bound handle for one workspace sheet.

    Args:
        runtime: Document runtime that owns the sheet snapshot.
        payload: Raw workspace sheet payload.
    """

    _sheet_type = "WORKSHEET"
    _sheet_internal_attrs = frozenset({"nodes", "relationships", "layout"})
    _runtime: DocumentRuntime
    nodes: WorkspaceNodesManager
    relationships: WorkspaceRelationshipsManager
    layout: WorkspaceLayoutManager

    def __init__(
        self,
        runtime: DocumentRuntime,
        payload: dict[str, Any],
        *,
        document_lookup: DocumentLookup | None = None,
    ) -> None:
        """Bind the workspace to its runtime and attach node/edge/layout managers.

        Args:
            runtime: Document runtime that owns the sheet snapshot.
            payload: Raw workspace sheet payload.
            document_lookup: Resolves a node to its bound document. The owning
                document supplies it. Without one, ``WorkspaceNode.document``
                raises.
        """
        super().__init__(runtime, payload)
        object.__setattr__(self, "_document_lookup", document_lookup)
        object.__setattr__(self, "nodes", WorkspaceNodesManager(self))
        object.__setattr__(self, "relationships", WorkspaceRelationshipsManager(self))
        object.__setattr__(self, "layout", WorkspaceLayoutManager(self))

    def duplicate(self, *, name: str) -> WorkspaceHandle:
        """Create a new workspace by copying this workspace's sheet and cells.

        The copy is taken from the workspace as the service stores it when the
        SDK holds the document lock, not from the payload this handle holds, so
        the stored nodes, links and positions are all carried over.

        Args:
            name: Name for the duplicated workspace.

        Returns:
            The newly created workspace handle.

        Raises:
            DocumentOperationError: If this workspace has no id or no longer
                exists on the document.
        """
        if self.id is None:
            raise DocumentRuntimeError("WorkspaceHandle has no id")
        # The held payload is SAND-hydrated on every real client, and the
        # write-back strip removed the whole stored graph from the copy.
        created = self._runtime.create_workspace(name=name, source_sheet_id=self.id)
        return WorkspaceHandle(
            self._runtime,
            created.to_dict(),
            document_lookup=object.__getattribute__(self, "_document_lookup"),
        )

    def to_dict(self) -> JsonObject:
        """Return a normalized JSON-serializable snapshot of the workspace wrapper."""
        payload = self.payload
        return {
            "id": self.id,
            "name": self.name,
            "title": self.title,
            "type": raw_str(payload, "type"),
            "tab_order": raw_int(payload, "tabOrder", "tab_order"),
            "version": raw_int(payload, "version"),
            "theme": raw_str(payload, "theme"),
            "layout": cast(Any, _clone_data(self.layout.get())),
            "nodes": [node.to_dict() for node in self.nodes.list()],
            "relationships": [relationship.to_dict() for relationship in self.relationships.list()],
        }

    def _document_from_node_payload(self, payload: Mapping[str, Any]) -> Document | None:
        entity_type_name = payload.get("entityTypeName")
        if not isinstance(entity_type_name, str):
            type_name = payload.get("type")
            if isinstance(type_name, str):
                entity_type_name = type_name
        if not isinstance(entity_type_name, str):
            return None

        document_id = payload.get("documentId")
        if not isinstance(document_id, str):
            node_id = payload.get("id")
            if isinstance(node_id, str) and "~" in node_id:
                document_id = node_id.split("~", 1)[1]
        if not isinstance(document_id, str):
            return None

        # This built a DocumentCollection here, through a function-level
        # import of the module that imports this one. That import was the last
        # edge of the documents import cycle, and the collection it built had
        # no workflows namespace, so a node's document could not list its tasks.
        lookup = cast("DocumentLookup | None", object.__getattribute__(self, "_document_lookup"))
        if lookup is None:
            raise DocumentRuntimeError("Workspace node document lookup requires documents support")
        return lookup(entity_type_name, document_id)

    def _network_cell_index(self) -> int | None:
        for index, cell in enumerate(self._cells_payload()):
            if not isinstance(cell, dict):
                continue
            if "networkData" in cell or cell.get("visualizationType") == "Network":
                return index
        return None

    def _network_cell_payload(self) -> dict[str, Any] | None:
        index = self._network_cell_index()
        if index is None:
            return None
        return self._cells_payload()[index]

    def _uses_network_data(self) -> bool:
        return self._network_cell_payload() is not None and "nodes" not in self.payload

    def _network_data_payload(self) -> dict[str, Any] | None:
        cell = self._network_cell_payload()
        if cell is None:
            return None
        network_data = cell.get("networkData")
        if not isinstance(network_data, dict):
            return None
        return cast(dict[str, Any], _clone_data(network_data))

    def _network_layout_payload(self) -> Any:
        network_data = self._network_data_payload()
        if network_data is None:
            return None
        options = network_data.get("options")
        if not isinstance(options, dict):
            return None
        layout = options.get("layout")
        return _clone_data(layout)

    def _nodes_payload(self) -> list[dict[str, Any]]:
        network_data = self._network_data_payload()
        if network_data is not None:
            raw_nodes = network_data.get("nodes", {})
            if isinstance(raw_nodes, dict):
                return [
                    {**_clone_data(node), "id": node_id}
                    for node_id, node in raw_nodes.items()
                    if isinstance(node, dict)
                ]
            if isinstance(raw_nodes, list):
                return [_clone_data(node) for node in raw_nodes if isinstance(node, dict)]
        nodes = self.payload.get("nodes", [])
        if not isinstance(nodes, list):
            return []
        return [_clone_data(node) for node in nodes if isinstance(node, dict)]

    def _relationships_payload(self) -> list[dict[str, Any]]:
        network_data = self._network_data_payload()
        if network_data is not None:
            raw_links = network_data.get("links", [])
            if isinstance(raw_links, list):
                return [_clone_data(link) for link in raw_links if isinstance(link, dict)]
        relationships = self.payload.get("relationships", [])
        if not isinstance(relationships, list):
            return []
        return [
            _clone_data(relationship)
            for relationship in relationships
            if isinstance(relationship, dict)
        ]

    def _synthesized_ids(self, kind: str) -> set[str]:
        """Ids of held nodes or links that SAND supplied and the service never stored."""
        network_data = self._network_data_payload() or {}
        synthesized = network_data.get(SYNTHESIZED_IDS_KEY)
        ids = synthesized.get(kind) if isinstance(synthesized, Mapping) else None
        return {item for item in ids if isinstance(item, str)} if isinstance(ids, list) else set()

    def _edit_graph(self, edit: Callable[[_FreshGraph], None]) -> None:
        """Apply ``edit`` to the stored graph as it is under the document lock.

        Every graph edit used to send back the sheet this handle held.
        A node or edge a colleague had added since was deleted, and with SAND
        configured the held graph was a synthesized one the service never
        stored. ``edit`` sees the service's own sheet, never the hydrated one,
        and must be pure computation.
        """

        def merge(fresh: dict[str, Any]) -> dict[str, Any]:
            edit(_FreshGraph(fresh))
            return fresh

        self._merge_payload(merge)

    def _add_node(
        self,
        payload: dict[str, Any],
        *,
        document: dict[str, Any] | None = None,
        make_id: Callable[[set[str]], str] | None = None,
    ) -> str:
        """Add one node, and its ``documents`` entry, to the fresh graph.

        Args:
            payload: Node payload. It is laid over a node with the same id that
                a colleague added in the meantime.
            document: ``documents`` entry of a network cell, added when absent.
            make_id: Builds the id from the ids under the lock when the caller
                gave none, so it never takes the id of a colleague's new node.

        Returns:
            The id the node was written with.
        """
        written: list[str] = []

        def edit(graph: _FreshGraph) -> None:
            node = cast(dict[str, Any], _clone_data(payload))
            if make_id is not None:
                node["id"] = make_id(graph.ids())
            node_id = node.get("id")
            if not isinstance(node_id, str):
                raise DocumentRuntimeError("Workspace node id must be a string")
            nodes = graph.nodes()
            nodes[node_id] = {**nodes.get(node_id, {}), **node}
            graph.set_nodes(nodes)
            if document is not None:
                documents = graph.documents()
                if not any(item.get("uniqueId") == document.get("uniqueId") for item in documents):
                    graph.set_documents([*documents, cast(dict[str, Any], _clone_data(document))])
            written[:] = [node_id]

        self._edit_graph(edit)
        return written[0]

    def _update_node(
        self, *, node_id: str, held: Mapping[str, Any], payload: Mapping[str, Any]
    ) -> None:
        """Write the keys in which ``payload`` differs from ``held`` onto the fresh node.

        A node that SAND supplied and the service never stored is written in
        full, because the service has nothing to lay the change over. That is
        the one case where synthesized node data is stored, and it covers only
        the node the caller edited, while its document is still on the canvas.
        """
        synthesized = node_id in self._synthesized_ids("nodes")

        def edit(graph: _FreshGraph) -> None:
            nodes = graph.nodes()
            if node_id in nodes:
                _apply_difference(nodes[node_id], held=held, payload=payload)
            elif synthesized and graph.has_document(node_id):
                nodes[node_id] = cast(dict[str, Any], _clone_data(dict(payload)))
            else:
                raise _gone("node", node_id)
            graph.set_nodes(nodes)

        self._edit_graph(edit)

    def _remove_node(self, node_id: str) -> None:
        """Remove a node, its edges and its ``documents`` entry from the fresh graph."""

        def edit(graph: _FreshGraph) -> None:
            nodes = graph.nodes()
            if node_id not in nodes and not graph.has_document(node_id):
                raise _gone("node", node_id)
            if nodes.pop(node_id, None) is not None:
                graph.set_nodes(nodes)
            links = graph.links()
            kept = [
                link
                for link in links
                if link.get("sourceId", link.get("source")) != node_id
                and link.get("targetId", link.get("target")) != node_id
            ]
            if len(kept) != len(links):
                graph.set_links(kept)
            documents = graph.documents()
            remaining = [
                item for item in documents if item.get("uniqueId") != _document_unique_id(node_id)
            ]
            if len(remaining) != len(documents):
                graph.set_documents(remaining)

        self._edit_graph(edit)

    def _add_relationship(
        self,
        payload: dict[str, Any],
        *,
        make_id: Callable[[set[str]], str] | None = None,
    ) -> str:
        """Add one edge to the fresh graph and return the id it was written with.

        The endpoints are not checked against the fresh nodes. An edge to a
        node that SAND supplies has no stored node to check.
        """
        written: list[str] = []

        def edit(graph: _FreshGraph) -> None:
            link = cast(dict[str, Any], _clone_data(payload))
            if make_id is not None:
                link["id"] = make_id(graph.ids())
            links = graph.links()
            for index, existing in enumerate(links):
                if existing.get("id") == link.get("id"):
                    links[index] = {**existing, **link}
                    break
            else:
                links.append(link)
            graph.set_links(links)
            written[:] = [cast(str, link["id"])]

        self._edit_graph(edit)
        return written[0]

    def _update_relationship(
        self, *, relationship_id: str, held: Mapping[str, Any], payload: Mapping[str, Any]
    ) -> None:
        """Write the keys in which ``payload`` differs from ``held`` onto the fresh edge.

        An edge that SAND supplied and the service never stored is written in
        full, as :meth:`_update_node` does for a node.
        """
        synthesized = relationship_id in self._synthesized_ids("links")

        def edit(graph: _FreshGraph) -> None:
            links = graph.links()
            for link in links:
                if link.get("id") == relationship_id:
                    _apply_difference(link, held=held, payload=payload)
                    break
            else:
                if not synthesized:
                    raise _gone("relationship", relationship_id)
                links.append(cast(dict[str, Any], _clone_data(dict(payload))))
            graph.set_links(links)

        self._edit_graph(edit)

    def _remove_relationship(self, relationship_id: str) -> None:
        """Remove one edge from the fresh graph.

        An edge that SAND supplied and the service never stored cannot be
        removed from the sheet. The write then leaves the graph as it is, and
        the edge comes back with the next read.
        """
        synthesized = relationship_id in self._synthesized_ids("links")

        def edit(graph: _FreshGraph) -> None:
            links = graph.links()
            kept = [link for link in links if link.get("id") != relationship_id]
            if len(kept) != len(links):
                graph.set_links(kept)
            elif not synthesized:
                raise _gone("relationship", relationship_id)

        self._edit_graph(edit)

    def _set_layout(self, layout: object) -> None:
        """Set the layout on the fresh sheet and leave nodes and edges alone."""

        def edit(graph: _FreshGraph) -> None:
            graph.set_layout(layout)

        self._edit_graph(edit)

    def _next_graph_id(self, *, prefix: str) -> str:
        known_ids = {
            cast(str, payload["id"])
            for payload in self._nodes_payload() + self._relationships_payload()
            if isinstance(payload.get("id"), str)
        }
        index = 1
        while f"{prefix}-{index}" in known_ids:
            index += 1
        return f"{prefix}-{index}"


def _next_free_id(
    prefix: str, known: set[str], *, compose: Callable[[str], str] | None = None
) -> str:
    """First ``prefix-N`` that is free in ``known``, bare and as ``compose(prefix-N)``."""
    index = 1
    while f"{prefix}-{index}" in known or (
        compose is not None and compose(f"{prefix}-{index}") in known
    ):
        index += 1
    candidate = f"{prefix}-{index}"
    return compose(candidate) if compose is not None else candidate


def _document_unique_id(node_id: str) -> str:
    # Every "~" was replaced, so a document id containing one produced a
    # unique id that matched nothing and removal left the document entry behind.
    # Only the first "~" separates the type from the id (see split("~", 1)).
    return node_id.replace("~", "#", 1)


def _gone(kind: str, item_id: str) -> DocumentRuntimeError:
    # The held graph still lists an item a colleague has deleted.
    # Writing it back would resurrect it, so the edit fails instead.
    return DocumentRuntimeError(
        f"Workspace {kind} {item_id} was not found on the sheet. It may have been deleted "
        "since this handle was read. Call refresh() and retry."
    )


def _apply_difference(
    target: dict[str, Any], *, held: Mapping[str, Any], payload: Mapping[str, Any]
) -> None:
    """Set the keys ``payload`` changed against ``held`` and drop the keys it removed."""
    for key in held:
        if key not in payload:
            target.pop(key, None)
    for key, value in payload.items():
        if key not in held or held[key] != value:
            target[key] = _clone_data(value)


class _FreshGraph:
    """The graph of one workspace sheet as the service stores it, edited in place.

    A workspace keeps its graph in the ``networkData`` of its network cell, or,
    in the older shape, in ``nodes`` and ``relationships`` on the sheet. Only
    the parts a setter is called for are written back, so an edit of the edges
    never adds an empty ``nodes`` to a sheet that stored none.
    """

    def __init__(self, sheet: dict[str, Any]) -> None:
        self._sheet = sheet
        cells = sheet.get("cells")
        self._cell: dict[str, Any] | None = next(
            (
                cell
                for cell in (cells if isinstance(cells, list) else [])
                if isinstance(cell, dict)
                and ("networkData" in cell or cell.get("visualizationType") == "Network")
            ),
            None,
        )
        self.network = self._cell is not None and "nodes" not in sheet

    def _network_data(self, *, create: bool = False) -> dict[str, Any]:
        cell = cast(dict[str, Any], self._cell)
        network_data = cell.get("networkData")
        if isinstance(network_data, dict):
            return network_data
        if create:
            cell["networkData"] = {}
            return cast(dict[str, Any], cell["networkData"])
        return {}

    def nodes(self) -> dict[str, dict[str, Any]]:
        raw = self._network_data().get("nodes") if self.network else self._sheet.get("nodes")
        if isinstance(raw, dict):
            return {key: node for key, node in raw.items() if isinstance(node, dict)}
        if isinstance(raw, list):
            return {
                cast(str, node["id"]): node
                for node in raw
                if isinstance(node, dict) and isinstance(node.get("id"), str)
            }
        return {}

    def set_nodes(self, nodes: dict[str, dict[str, Any]]) -> None:
        if not self.network:
            self._sheet["nodes"] = list(nodes.values())
            return
        network_data = self._network_data(create=True)
        as_list = isinstance(network_data.get("nodes"), list)
        network_data["nodes"] = list(nodes.values()) if as_list else nodes
        network_data["numNodes"] = len(nodes)

    def links(self) -> list[dict[str, Any]]:
        raw = (
            self._network_data().get("links") if self.network else self._sheet.get("relationships")
        )
        return [link for link in raw if isinstance(link, dict)] if isinstance(raw, list) else []

    def set_links(self, links: list[dict[str, Any]]) -> None:
        if self.network:
            self._network_data(create=True)["links"] = links
        else:
            self._sheet["relationships"] = links

    def documents(self) -> list[dict[str, Any]]:
        raw = self._cell.get("documents") if self.network and self._cell is not None else None
        return [item for item in raw if isinstance(item, dict)] if isinstance(raw, list) else []

    def set_documents(self, documents: list[dict[str, Any]]) -> None:
        if self.network and self._cell is not None:
            self._cell["documents"] = documents

    def has_document(self, node_id: str) -> bool:
        unique_id = _document_unique_id(node_id)
        return any(item.get("uniqueId") == unique_id for item in self.documents())

    def ids(self) -> set[str]:
        link_ids = {
            cast(str, link["id"]) for link in self.links() if isinstance(link.get("id"), str)
        }
        return set(self.nodes()) | link_ids

    def set_layout(self, layout: object) -> None:
        if not self.network:
            self._sheet["layout"] = _clone_data(layout)
            self._sheet["jsonLayout"] = layout if isinstance(layout, str) else json.dumps(layout)
            return
        network_data = self._network_data(create=True)
        options = network_data.get("options")
        if not isinstance(options, dict):
            options = {}
        options["layout"] = _clone_data(layout)
        network_data["options"] = options


class WorkspacesManager:
    """Bound helper for workspace sheets attached to one document.

    Args:
        runtime: Document runtime bound to the current document snapshot.
    """

    def __init__(
        self, runtime: DocumentRuntime, *, document_lookup: DocumentLookup | None = None
    ) -> None:
        """Bind the manager to the document runtime whose workspaces it manages.

        Args:
            runtime: Document runtime bound to the current document snapshot.
            document_lookup: Resolves a workspace node to its bound document.
        """
        self._runtime = runtime
        self._document_lookup = document_lookup

    def _handle(self, payload: dict[str, Any]) -> WorkspaceHandle:
        return WorkspaceHandle(self._runtime, payload, document_lookup=self._document_lookup)

    def list(self) -> builtins.list[WorkspaceHandle]:
        """List workspace sheets attached to the document."""
        return [
            self._handle(sheet.to_dict())
            for sheet in self._runtime.list_sheets(sheet_type="WORKSHEET")
        ]

    async def list_async(self) -> builtins.list[WorkspaceHandle]:
        """Asynchronously list workspace sheets attached to the document."""
        return [
            self._handle(sheet.to_dict())
            for sheet in await self._runtime.list_sheets_async(sheet_type="WORKSHEET")
        ]

    def get(self, *, workspace_id: int) -> WorkspaceHandle | None:
        """Fetch one workspace sheet by id.

        Args:
            workspace_id: Workspace sheet identifier.

        Returns:
            The bound workspace handle, or ``None`` when it does not exist.
        """
        sheet = self._runtime.get_sheet(sheet_id=workspace_id, sheet_type="WORKSHEET")
        if sheet is None:
            return None
        return self._handle(sheet.to_dict())

    async def get_async(self, *, workspace_id: int) -> WorkspaceHandle | None:
        """Asynchronously fetch one workspace sheet by id.

        Args:
            workspace_id: Workspace sheet identifier.

        Returns:
            The bound workspace handle, or ``None`` when it does not exist.
        """
        sheet = await self._runtime.get_sheet_async(sheet_id=workspace_id, sheet_type="WORKSHEET")
        if sheet is None:
            return None
        return self._handle(sheet.to_dict())

    def create(
        self,
        *,
        name: str,
        cells: builtins.list[dict[str, Any]] | None = None,
        tab_order: int | None = None,
        **extra: Any,
    ) -> WorkspaceHandle:
        """Create a new workspace sheet for the document.

        Args:
            name: Workspace name.
            cells: Optional initial worksheet cell payloads.
            tab_order: Optional tab-order value.
            **extra: Additional worksheet payload fields.

        Returns:
            The created workspace handle.
        """
        created = self._runtime.create_workspace(
            name=name,
            cells=cells,
            tab_order=tab_order,
            extra=extra,
        )
        return self._handle(created.to_dict())

    async def create_async(
        self,
        *,
        name: str,
        cells: builtins.list[dict[str, Any]] | None = None,
        tab_order: int | None = None,
        **extra: Any,
    ) -> WorkspaceHandle:
        """Asynchronously create a new workspace sheet for the document.

        Args:
            name: Workspace name.
            cells: Optional initial worksheet cell payloads.
            tab_order: Optional tab-order value.
            **extra: Additional worksheet payload fields.

        Returns:
            The created workspace handle.
        """
        created = await self._runtime.create_workspace_async(
            name=name,
            cells=cells,
            tab_order=tab_order,
            extra=extra,
        )
        return self._handle(created.to_dict())

    def delete(self, *, workspace_id: int) -> None:
        """Delete a workspace sheet by id.

        Args:
            workspace_id: Workspace sheet identifier.
        """
        self._runtime.delete_sheet(sheet_id=workspace_id, sheet_type="WORKSHEET")

    async def delete_async(self, *, workspace_id: int) -> None:
        """Asynchronously delete a workspace sheet by id.

        Args:
            workspace_id: Workspace sheet identifier.
        """
        await self._runtime.delete_sheet_async(sheet_id=workspace_id, sheet_type="WORKSHEET")

    def copy_from(
        self,
        source: Document | tuple[str, str],
        *,
        workspace_ids: Sequence[int],
    ) -> builtins.list[WorkspaceHandle]:
        """Copy workspace sheets from another document onto this document.

        Each id is verified to be a workspace (``WORKSHEET``) of the source
        before anything is sent; copying a document onto itself is refused.

        Args:
            source: The document that owns the workspaces: a bound
                ``Document``, a ``(type, id)`` tuple, or any object exposing
                document-like identifier attributes.
            workspace_ids: Identifiers of the source workspaces to copy.

        Returns:
            The newly created workspace handles on this document, in tab order.

        Raises:
            DocumentOperationError: If ``workspace_ids`` is empty, an id is not
                a workspace of the source, the source is this document, or the
                document type is read-only.
        """
        sheets = _copy_sheets_from(
            self._runtime,
            source,
            sheet_ids=workspace_ids,
            sheet_type="WORKSHEET",
            noun="workspace",
        )
        return [self._handle(sheet.to_dict()) for sheet in sheets]

    async def copy_from_async(
        self,
        source: Document | tuple[str, str],
        *,
        workspace_ids: Sequence[int],
    ) -> builtins.list[WorkspaceHandle]:
        """Asynchronously copy workspace sheets from another document onto this one.

        Args:
            source: The document that owns the workspaces: a bound
                ``Document``, a ``(type, id)`` tuple, or any object exposing
                document-like identifier attributes.
            workspace_ids: Identifiers of the source workspaces to copy.

        Returns:
            The newly created workspace handles on this document, in tab order.

        Raises:
            DocumentOperationError: If ``workspace_ids`` is empty, an id is not
                a workspace of the source, the source is this document, or the
                document type is read-only.
        """
        sheets = await _copy_sheets_from_async(
            self._runtime,
            source,
            sheet_ids=workspace_ids,
            sheet_type="WORKSHEET",
            noun="workspace",
        )
        return [self._handle(sheet.to_dict()) for sheet in sheets]
