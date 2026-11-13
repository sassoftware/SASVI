# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Raw API namespace and the typed op-module seam for preview builders.

This package exposes the thin per-service facades (:class:`SandAPI`,
:class:`AlertsAPI`, …) assembled into :class:`APINamespace`, the object
reachable as ``client.api``.

It also owns the **op-module seam** (:func:`op_module`): a typed registry
that hands a generated openapi-python-client endpoint module to preview
builders through the ``sasvi.api`` layer, so those builders no longer import
generated internals from ``sasvi._generated`` directly. The registry is the
single place the api layer's dependency on generated endpoint modules is
declared.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, cast

from ..errors import SVIError
from ._namespace import APINamespace
from .alerts import AlertsAPI
from .datahub import DatahubAPI
from .files import FilesAPI
from .folders import FoldersAPI
from .sand import SandAPI
from .transport import TransportAPI
from .workflows import WorkflowsAPI

if TYPE_CHECKING:
    from .._preview import OpModule

__all__ = [
    "APINamespace",
    "AlertsAPI",
    "DatahubAPI",
    "FilesAPI",
    "FoldersAPI",
    "SandAPI",
    "TransportAPI",
    "WorkflowsAPI",
    "op_module",
]


# ---------------------------------------------------------------------------
# Op-module seam
# ---------------------------------------------------------------------------

# Keys are the generated endpoint short names. Scope today is the sand
# search/network family the preview subsystem builds against; later phases
# extend this registry rather than re-importing generated modules at call
# sites.
# These six modules were imported here at the top, so `import sasvi.api`
# loaded the SAND search models before anyone built a preview. The registry
# holds module names and `op_module` imports the one that is asked for.
_OP_MODULES: dict[str, str] = {
    "search": "sasvi._generated.sand.api.search.search",
    "highlight": "sasvi._generated.sand.api.search.highlight",
    "graph_search": "sasvi._generated.sand.api.network.graph_search",
    "graph_traversal": "sasvi._generated.sand.api.network.graph_traversal",
    "paths_search": "sasvi._generated.sand.api.network.paths_search",
    "related_objects_search": "sasvi._generated.sand.api.network.related_objects_search",
}


def op_module(name: str) -> OpModule:
    """Return the generated endpoint module registered under ``name``.

    This is the typed seam preview builders use to obtain a generated
    op-module (an :class:`sasvi._preview.OpModule`) through the ``sasvi.api``
    layer, instead of importing ``sasvi._generated`` endpoint modules
    directly. Pass the result straight to
    :func:`sasvi._preview.build_preview`.

    Args:
        name: Registry key, the generated endpoint's short name (e.g.
            ``"search"``, ``"graph_search"``).

    Returns:
        The generated endpoint module satisfying :class:`OpModule`.

    Raises:
        SVIError: If no op-module is registered under ``name``.
    """
    try:
        module_name = _OP_MODULES[name]
    except KeyError:
        known = ", ".join(sorted(_OP_MODULES))
        raise SVIError(
            f"No generated op-module registered under {name!r}. "
            f"Known op-modules: {known}."
        ) from None
    return cast("OpModule", importlib.import_module(module_name))
