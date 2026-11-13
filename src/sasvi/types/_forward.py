# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# Lazy forwarding of a service's generated models into ``sasvi.types.<service>``,
# beside the generated wire types (UNSET, Response, File, ...) that module
# star-imports.

from __future__ import annotations

from collections.abc import Callable, MutableMapping
from types import ModuleType
from typing import Any

# A generated model whose name is also a generated wire type of the same service.
# The wire type keeps the name and the model is exported under the new one. The
# table is explicit so a spec refresh that adds a collision fails
# tests/test_types_namespace.py instead of one name silently hiding the other.
_RENAMED_MODELS: dict[str, dict[str, str]] = {
    # ``models.File`` is attachment metadata; ``types.File`` is the upload payload.
    "datahub": {"File": "FileModel"},
}


def _forward(
    namespace: MutableMapping[str, Any],
    service: str,
    models: ModuleType,
    wire_names: tuple[str, ...] | list[str],
) -> tuple[list[str], Callable[[str], Any], Callable[[], list[str]]]:
    # `from .._generated.<service>.models import *` asks the lazy package for
    # every name in its `__all__`, which imports every model submodule and undoes
    # the laziness. Forward each name instead, so a model loads when it is named.
    renamed = _RENAMED_MODELS.get(service, {})
    sources = {renamed.get(name, name): name for name in models.__all__}
    exports = [*wire_names, *sources]
    module_name = namespace["__name__"]

    def __getattr__(name: str) -> Any:
        try:
            source = sources[name]
        except KeyError:
            raise AttributeError(f"module {module_name!r} has no attribute {name!r}") from None
        value = getattr(models, source)
        namespace[name] = value
        return value

    def __dir__() -> list[str]:
        return sorted({*namespace, *exports})

    return exports, __getattr__, __dir__
