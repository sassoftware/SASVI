# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The ``client.api`` namespace, and the lazy operation-module alias the facades use."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from types import ModuleType
from typing import TYPE_CHECKING, Any

# The facades import `_LazyOp` from here, so this module must not import them
# at runtime. The annotations below are strings and need the names only for
# type checkers.
if TYPE_CHECKING:
    from .alerts import AlertsAPI
    from .datahub import DatahubAPI
    from .files import FilesAPI
    from .folders import FoldersAPI
    from .sand import SandAPI
    from .transport import TransportAPI
    from .workflows import WorkflowsAPI


class _LazyOp:
    """Stand-in for one generated operation module, imported on first use.

    Each facade imported every operation module at the top, and each of
    those imports the models it names, so ``import sasvi`` loaded about 1,300
    generated modules before a caller had made one request. A facade now binds
    each alias to a ``_LazyOp``. The first attribute access (a call to
    ``.sync``, or an annotation ``typing.get_type_hints`` evaluates) imports the
    module. Two threads racing there both go through the import lock and get
    the same module object.

    Args:
        module_name: Absolute name of the operation module.
    """

    __slots__ = ("_module", "_module_name")

    def __init__(self, module_name: str) -> None:
        """Remember the module to import.

        Args:
            module_name: Absolute name of the operation module.
        """
        self._module_name = module_name
        self._module: ModuleType | None = None

    def __getattr__(self, name: str) -> Any:
        module = self._module
        if module is None:
            module = importlib.import_module(self._module_name)
            self._module = module
        return getattr(module, name)

    def __repr__(self) -> str:
        """Return a representation that names the module and whether it is loaded."""
        state = "loaded" if self._module is not None else "not loaded"
        return f"_LazyOp({self._module_name!r}, {state})"


@dataclass(frozen=True)
class APINamespace:
    alerts: AlertsAPI
    datahub: DatahubAPI
    files: FilesAPI
    folders: FoldersAPI
    sand: SandAPI
    transport: TransportAPI
    workflows: WorkflowsAPI
