# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Lazy ``models/__init__.py`` for a generated service (PEP 562)."""

from __future__ import annotations

import ast
from pathlib import Path

# Every generated `models/__init__.py` imported every model, and every
# facade imported every operation module, so `import sasvi` loaded about 1,400
# modules (0.7 s warm, 4.5 s cold) before a caller had named one of them.

_TEMPLATE = '''"""Contains all the data models used in inputs/outputs"""

# This file is rewritten by tools/generate_sdk (write_lazy_models_init). A model
# is imported the first time it is named, not when the package is.

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
{type_checking_imports}
_LAZY: dict[str, str] = {{
{lazy_entries}}}

__all__ = (
{all_entries})


def __getattr__(name: str) -> Any:
    try:
        submodule = _LAZY[name]
    except KeyError:
        raise AttributeError(f"module {{__name__!r}} has no attribute {{name!r}}") from None
    value = getattr(importlib.import_module(f".{{submodule}}", __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({{*globals(), *__all__}})
'''


def parse_models_init(source: str) -> dict[str, str]:
    """Map each name a generated ``models/__init__.py`` exports to its submodule.

    Args:
        source: The ``__init__.py`` the generator emitted.

    Returns:
        ``{exported name: submodule}``, sorted by name.

    Raises:
        ValueError: When the file holds an import this rewrite cannot defer (an
            absolute or aliased one), a name two submodules both export, or an
            ``__all__`` that disagrees with the imports.
    """
    tree = ast.parse(source)
    mapping: dict[str, str] = {}
    declared: list[str] | None = None
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            if node.level != 1 or node.module is None:
                raise ValueError(
                    f"models/__init__.py has an import that is not `from .x`: {ast.unparse(node)}"
                )
            for alias in node.names:
                if alias.asname is not None or alias.name == "*":
                    raise ValueError(
                        f"models/__init__.py has an aliased or star import: {ast.unparse(node)}"
                    )
                previous = mapping.get(alias.name)
                if previous is not None and previous != node.module:
                    raise ValueError(
                        f"model name {alias.name!r} is exported by both {previous!r} "
                        f"and {node.module!r}"
                    )
                mapping[alias.name] = node.module
        elif isinstance(node, ast.Import):
            raise ValueError(f"models/__init__.py has a plain import: {ast.unparse(node)}")
        elif isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "__all__" for target in node.targets
        ):
            declared = list(ast.literal_eval(node.value))
    if declared is not None and sorted(declared) != sorted(mapping):
        raise ValueError("models/__init__.py: __all__ does not match the imported names")
    return dict(sorted(mapping.items()))


def render_lazy_models_init(mapping: dict[str, str]) -> str:
    """Render the PEP 562 ``models/__init__.py`` for ``mapping``.

    Args:
        mapping: ``{exported name: submodule}``.

    Returns:
        The module source.
    """
    names = sorted(mapping)
    type_checking_imports = "".join(f"    from .{mapping[name]} import {name}\n" for name in names)
    if not names:
        type_checking_imports = "    pass\n"
    return _TEMPLATE.format(
        type_checking_imports=type_checking_imports,
        lazy_entries="".join(f'    "{name}": "{mapping[name]}",\n' for name in names),
        all_entries="".join(f'    "{name}",\n' for name in names),
    )


def write_lazy_models_init(generated_output_path: Path) -> int:
    """Replace the eager ``models/__init__.py`` with a lazy one.

    Args:
        generated_output_path: Root of one service's generated package.

    Returns:
        The number of model names the package exports.
    """
    init_path = generated_output_path / "models" / "__init__.py"
    if not init_path.exists():
        return 0
    mapping = parse_models_init(init_path.read_text())
    init_path.write_text(render_lazy_models_init(mapping))
    return len(mapping)
