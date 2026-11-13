# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Operation index + raw facade rendering (src/sasvi/api/<service>.py)."""

from __future__ import annotations

import ast
import builtins
import pprint
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from ._specs import FACADE_CLASS_NAMES, ServiceSpec


def iter_operation_modules(generated_output_path: Path) -> Iterable[str]:
    api_dir = generated_output_path / "api"
    for file_path in sorted(api_dir.rglob("*.py")):
        if file_path.name == "__init__.py":
            continue
        yield (
            file_path
            .relative_to(generated_output_path)
            .with_suffix("")
            .as_posix()
            .replace("/", ".")
        )


def operation_module_callables(generated_output_path: Path, module_path: str) -> set[str]:
    module_file_path = generated_output_path / Path(*module_path.split(".")).with_suffix(".py")
    source = module_file_path.read_text()
    module_ast = ast.parse(source)
    return {
        node.name
        for node in module_ast.body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    }


#: Facade method names two different operations both want, kept deliberately.
#:
#: The alerts spec has an operation literally named ``create_handle_import_async``
#: (a server-side asynchronous import) alongside ``create_handle_import``. The
#: `_async` suffix the facade appends to build async twins therefore collides
#: with a real operation name. The sorted walk resolves it the same way it
#: always has -- the real operation wins, so `create_handle_import_async` is a
#: *synchronous* call -- and renaming either one would break raw callers, or
#: worse, silently turn an awaited call into a coroutine nobody awaits.
#:
#: The cost is that `create_handle_import`'s plain async twin is unreachable;
#: its async form is available as `create_handle_import_detailed_async`.
#: Everything else that collides is a bug, so the guard below raises.
ALLOWED_OPERATION_NAME_COLLISIONS = frozenset({"create_handle_import_async"})


def write_operation_index(generated_output_path: Path) -> None:
    operation_index: dict[str, dict[str, str]] = {}
    sources: dict[str, str] = {}

    def record(name: str, entry: dict[str, str]) -> None:
        # A silently overwritten name drops an operation from the raw
        # facade, and nothing used to notice.
        previous = sources.get(name)
        if previous is not None and previous != entry["module"]:
            if name not in ALLOWED_OPERATION_NAME_COLLISIONS:
                raise ValueError(
                    f"operation name {name!r} is claimed by both {previous!r} and "
                    f"{entry['module']!r}; rename one in the spec normalizer, or add it "
                    "to ALLOWED_OPERATION_NAME_COLLISIONS with the reason"
                )
        operation_index[name] = entry
        sources[name] = entry["module"]

    for module_path in iter_operation_modules(generated_output_path):
        base_name = module_path.rsplit(".", 1)[-1]
        available = operation_module_callables(generated_output_path, module_path)
        if "sync" in available:
            record(base_name, {"module": module_path, "callable": "sync"})
        elif "sync_detailed" in available:
            record(
                base_name,
                {
                    "module": module_path,
                    "callable": "sync_detailed",
                    "parsed_from_detailed": "true",
                },
            )
        if "sync_detailed" in available:
            record(
                f"{base_name}_detailed",
                {"module": module_path, "callable": "sync_detailed"},
            )
        if "asyncio" in available:
            record(f"{base_name}_async", {"module": module_path, "callable": "asyncio"})
        elif "asyncio_detailed" in available:
            record(
                f"{base_name}_async",
                {
                    "module": module_path,
                    "callable": "asyncio_detailed",
                    "parsed_from_detailed": "true",
                },
            )
        if "asyncio_detailed" in available:
            record(
                f"{base_name}_detailed_async",
                {"module": module_path, "callable": "asyncio_detailed"},
            )

    operation_index_path = generated_output_path / "_operation_index.py"
    operation_index_path.write_text(
        "from __future__ import annotations\n\n"
        f"OPERATION_INDEX = {pprint.pformat(operation_index, sort_dicts=True)}\n"
    )


@dataclass(frozen=True)
class ParsedOperationParameter:
    name: str
    default: str | None
    annotation: str | None


@dataclass(frozen=True)
class ParsedOperationCallable:
    is_async: bool
    parameters: tuple[ParsedOperationParameter, ...]
    return_annotation: str | None


def load_operation_index(generated_output_path: Path) -> dict[str, dict[str, str]]:
    operation_index_path = generated_output_path / "_operation_index.py"
    # The index was exec()'d, which runs any code the generated file
    # holds. It is a literal, so it is read as one; anything else fails.
    tree = ast.parse(operation_index_path.read_text())
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == "OPERATION_INDEX"
        ):
            return cast(dict[str, dict[str, str]], ast.literal_eval(node.value))
    raise ValueError(f"{operation_index_path} does not assign OPERATION_INDEX")


#: Names that must resolve without a module prefix: builtins and typing's Any.
_UNQUALIFIED_NAMES = frozenset(dir(builtins)) | {"Any", "None", "True", "False"}

#: 108 generated op modules annotate with ``Unset`` without importing it. That
#: is harmless there (their annotations are never evaluated) but breaks
#: ``get_type_hints`` on the facade, so these always come from the service's own
#: ``types`` module, which defines them.
_TYPES_MODULE_NAMES = frozenset({"Response", "UNSET", "Unset"})

_TYPES_ALIAS = "_types"


def _qualify_annotation(expression: str, *, module_alias: str) -> str:
    """Rewrite an annotation so its names resolve inside the facade module.

    The facade imports each operation module under an alias, so ``Error2``
    becomes ``_op7.Error2``: the op module already imports every name its own
    annotations use. Builtins and ``Any`` are left bare, and the three names
    from ``types`` are taken from the service's ``types`` module.

    Args:
        expression: The annotation source from the generated operation.
        module_alias: Alias the facade imports that operation module under.

    Returns:
        The rewritten annotation source.
    """
    tree = ast.parse(expression, mode="eval")

    class Qualify(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.AST:
            if node.id in _UNQUALIFIED_NAMES:
                return node
            owner = _TYPES_ALIAS if node.id in _TYPES_MODULE_NAMES else module_alias
            return ast.copy_location(
                ast.Attribute(
                    value=ast.Name(id=owner, ctx=ast.Load()),
                    attr=node.id,
                    ctx=node.ctx,
                ),
                node,
            )

    qualified = Qualify().visit(tree)
    ast.fix_missing_locations(qualified)
    return _dedupe_union(ast.unparse(qualified))


def _dedupe_union(annotation: str) -> str:
    """Collapse repeated members of a top-level ``X | Y`` union.

    The generator emits a member once per content type, so a body that accepts
    both JSON and multipart renders as ``SelectionRep | SelectionRep | Unset``.
    Both names resolve through the same alias here, so the repeat is a repeat.

    Args:
        annotation: A qualified annotation.

    Returns:
        The annotation with duplicate top-level members removed, order kept.
    """
    tree = ast.parse(annotation, mode="eval").body
    if not (isinstance(tree, ast.BinOp) and isinstance(tree.op, ast.BitOr)):
        return annotation

    members: list[str] = []

    def flatten(node: ast.expr) -> None:
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            flatten(node.left)
            flatten(node.right)
            return
        rendered = ast.unparse(node)
        if rendered not in members:
            members.append(rendered)

    flatten(tree)
    return " | ".join(members)


def _unwrap_response(annotation: str) -> str:
    """Return what ``.parsed`` yields for a ``Response[T]`` annotation.

    Proxies built from ``sync_detailed`` return ``.parsed``, so their annotation
    is the payload, not the envelope.

    Args:
        annotation: The operation's own return annotation.

    Returns:
        ``T | None``, or the annotation unchanged when it is not a ``Response``.
    """
    tree = ast.parse(annotation, mode="eval").body
    if not (
        isinstance(tree, ast.Subscript)
        and isinstance(tree.value, ast.Name)
        and tree.value.id == "Response"
    ):
        return annotation
    inner = ast.unparse(tree.slice)
    if inner == "Any":
        return inner
    return f"{inner} | None"


def _qualify_default_expression(expression: str, *, module_alias: str) -> str:
    expression_tree = ast.parse(expression, mode="eval")

    class QualifyNames(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.AST:
            if node.id in {"False", "None", "True"}:
                return node
            # A default is evaluated when the facade class is defined.
            # `_op_x.UNSET` would import operation module `x` right then, for
            # every operation, which is the eager load the lazy aliases remove.
            # `UNSET` is the same object in the service's `types` module.
            owner = _TYPES_ALIAS if node.id in _TYPES_MODULE_NAMES else module_alias
            return ast.copy_location(
                ast.Attribute(
                    value=ast.Name(id=owner, ctx=ast.Load()),
                    attr=node.id,
                    ctx=node.ctx,
                ),
                node,
            )

    qualified = QualifyNames().visit(expression_tree)
    ast.fix_missing_locations(qualified)
    return ast.unparse(qualified)


def parse_operation_callable(
    generated_output_path: Path,
    *,
    module_path: str,
    callable_name: str,
) -> ParsedOperationCallable:
    module_file_path = generated_output_path / Path(*module_path.split(".")).with_suffix(".py")
    source = module_file_path.read_text()
    module_ast = ast.parse(source)

    for node in module_ast.body:
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        if node.name != callable_name:
            continue

        positional_parameters = list(node.args.posonlyargs) + list(node.args.args)
        positional_defaults = list(node.args.defaults)
        positional_default_offset = len(positional_parameters) - len(positional_defaults)
        positional_default_map = {
            positional_default_offset + index: default
            for index, default in enumerate(positional_defaults)
        }

        parameters: list[ParsedOperationParameter] = []
        for index, parameter in enumerate(positional_parameters):
            if parameter.arg == "client":
                continue
            default_node = positional_default_map.get(index)
            default = (
                ast.get_source_segment(source, default_node) if default_node is not None else None
            )
            parameters.append(
                ParsedOperationParameter(
                    name=parameter.arg,
                    default=default,
                    # `ast.unparse`, not `get_source_segment`: an annotation
                    # that wraps across lines keeps its indentation in the
                    # source slice, and re-parsing that raises IndentationError.
                    annotation=(
                        ast.unparse(parameter.annotation)
                        if parameter.annotation is not None
                        else None
                    ),
                )
            )

        for parameter, default_node in zip(
            node.args.kwonlyargs,
            node.args.kw_defaults,
            strict=True,
        ):
            if parameter.arg == "client":
                continue
            default = (
                ast.get_source_segment(source, default_node) if default_node is not None else None
            )
            parameters.append(
                ParsedOperationParameter(
                    name=parameter.arg,
                    default=default,
                    # `ast.unparse`, not `get_source_segment`: an annotation
                    # that wraps across lines keeps its indentation in the
                    # source slice, and re-parsing that raises IndentationError.
                    annotation=(
                        ast.unparse(parameter.annotation)
                        if parameter.annotation is not None
                        else None
                    ),
                )
            )

        return ParsedOperationCallable(
            is_async=isinstance(node, ast.AsyncFunctionDef),
            parameters=tuple(parameters),
            return_annotation=(ast.unparse(node.returns) if node.returns is not None else None),
        )

    raise ValueError(f"Could not find {callable_name} in {module_file_path}")


def indent_block(block: str, spaces: int) -> str:
    """Re-indent a rendered argument block by ``spaces`` extra columns.

    Args:
        block: Lines already rendered at the base indentation.
        spaces: Extra columns to add to each line.

    Returns:
        The re-indented block, unchanged when it is empty.
    """
    if not block:
        return block
    pad = " " * spaces
    return "".join(f"{pad}{line}\n" for line in block.splitlines())


def operation_module_alias(module_path: str) -> str:
    """Name the facade alias of one operation module.

    The aliases were numbered in sorted order (``_op0``, ``_op1``, ...),
    so adding one operation renumbered every alias after it and the facade diff
    ran to thousands of lines in which no reviewer could see a rename. The
    alias is now the operation module's own name.

    Args:
        module_path: Dotted path under the service package, e.g.
            ``api.queues.update_queue``.

    Returns:
        The alias, e.g. ``_op_update_queue``.
    """
    return f"_op_{module_path.rsplit('.', 1)[-1]}"


def render_facade_module(service_name: str, generated_output_path: Path) -> str:
    class_name = FACADE_CLASS_NAMES[service_name]
    operation_index = load_operation_index(generated_output_path)
    module_aliases: dict[str, str] = {}
    alias_owners: dict[str, str] = {}
    methods: list[str] = []

    for operation_name, target in sorted(operation_index.items()):
        module_path = target["module"]
        callable_name = target["callable"]
        parsed_from_detailed = target.get("parsed_from_detailed") == "true"
        module_alias = module_aliases.get(module_path)
        if module_alias is None:
            module_alias = operation_module_alias(module_path)
            claimed_by = alias_owners.get(module_alias)
            if claimed_by is not None:
                raise ValueError(
                    f"facade alias {module_alias!r} is claimed by both {claimed_by!r} and "
                    f"{module_path!r}; rename one operation in the spec normalizer"
                )
            alias_owners[module_alias] = module_path
            module_aliases[module_path] = module_alias

        parsed = parse_operation_callable(
            generated_output_path,
            module_path=module_path,
            callable_name=callable_name,
        )

        rendered_parameters: list[str] = []
        for parameter in parsed.parameters:
            rendered_parameter = parameter.name
            # Carry the generated operation's own types through, so a
            # type checker can see what `client.api.<service>.<op>` accepts.
            if parameter.annotation is not None:
                rendered_parameter += (
                    f": {_qualify_annotation(parameter.annotation, module_alias=module_alias)}"
                )
            if parameter.default is not None:
                rendered_default = _qualify_default_expression(
                    parameter.default,
                    module_alias=module_alias,
                )
                rendered_parameter += f" = {rendered_default}"
            rendered_parameters.append(rendered_parameter)

        if parsed.return_annotation is None:
            rendered_return = "None"
        else:
            payload = parsed.return_annotation
            if parsed_from_detailed:
                payload = _unwrap_response(payload)
            rendered_return = _qualify_annotation(payload, module_alias=module_alias)

        if rendered_parameters:
            signature = (
                f"    {'async ' if parsed.is_async else ''}def {operation_name}(\n"
                "        self,\n"
                "        *,\n"
                + "".join(
                    f"        {rendered_parameter},\n" for rendered_parameter in rendered_parameters
                )
                + f"    ) -> {rendered_return}:\n"
            )
        else:
            signature = (
                f"    {'async ' if parsed.is_async else ''}def {operation_name}(self)"
                f" -> {rendered_return}:\n"
            )

        if rendered_parameters:
            call_arguments = "".join(
                f"            {parameter.name}={parameter.name},\n"
                for parameter in parsed.parameters
            )
            detailed_call_arguments = "".join(
                f"                {parameter.name}={parameter.name},\n"
                for parameter in parsed.parameters
            )
        else:
            call_arguments = ""
            detailed_call_arguments = ""

        await_prefix = "await " if parsed.is_async else ""
        if parsed_from_detailed:
            # The generated module has no plain `sync`/`asyncio`, so unwrap the
            # detailed response the same way the generator's wrapper does.
            call = (
                "            return (\n"
                f"                {await_prefix}{module_alias}.{callable_name}(\n"
                "                    client=self._client,\n"
                f"{indent_block(detailed_call_arguments, 4)}"
                "                )\n"
                "            ).parsed\n"
            )
        else:
            call = (
                f"            return {await_prefix}{module_alias}.{callable_name}(\n"
                "                client=self._client,\n"
                f"{indent_block(call_arguments, 4)}"
                "            )\n"
            )
        # The generated layer raises its own exception types. Translate
        # them here, the one place every raw operation runs, so callers of
        # `client.api.*` and of the handwritten services both see sasvi.errors.
        method_body = (
            '        """Proxy to the generated raw operation."""\n'
            "        try:\n"
            f"{call}"
            "        except _GENERATED_ERRORS as exc:\n"
            "            raise _translate_generated_error(\n"
            f'                "{service_name}", "{operation_name}", exc\n'
            "            ) from exc\n"
        )
        methods.append(signature + method_body)

    # The facade imported every operation module at the top, which
    # loaded every model they name. Each alias is now a `_LazyOp` that imports
    # its module on first use; the real import stays visible to type checkers.
    typed_imports = []
    lazy_bindings = []
    for module_path, module_alias in sorted(module_aliases.items()):
        module_parent, module_name = module_path.rsplit(".", 1)
        typed_imports.append(
            f"    from .._generated.{service_name}.{module_parent} import (\n"
            f"        {module_name} as {module_alias},\n"
            "    )"
        )
        lazy_bindings.append(
            f'    {module_alias} = _LazyOp("sasvi._generated.{service_name}.{module_path}")'
        )
    imports_block = (
        "if TYPE_CHECKING:\n" + "\n".join(typed_imports) + "\nelse:\n" + "\n".join(lazy_bindings)
        if module_aliases
        else ""
    )
    methods_block = "\n".join(methods)
    return (
        "from __future__ import annotations\n"
        "# ruff: noqa: E501,I001\n\n"
        "# This file is generated by tools/generate_sdk. Do not edit by hand.\n\n"
        "from typing import TYPE_CHECKING, Any\n\n"
        f"from .._generated.{service_name} import errors as _errors\n"
        f"from .._generated.{service_name} import types as {_TYPES_ALIAS}\n"
        f"from .._generated.{service_name}.client import AuthenticatedClient, Client\n"
        "from ..errors import _translate_generated_error\n"
        "from ._namespace import _LazyOp\n\n"
        f"{imports_block}\n\n"
        "_GENERATED_ERRORS = (_errors.MalformedResponse, _errors.UnexpectedStatus)\n\n\n"
        f"class {class_name}:\n"
        f'    """Concrete raw facade for the `{service_name}` service."""\n\n'
        "    def __init__(self, client: AuthenticatedClient | Client) -> None:\n"
        "        self._client = client\n\n"
        f"{methods_block}\n"
        f'\n__all__ = ["{class_name}"]\n'
    )


def write_service_facade(
    service: ServiceSpec,
    generated_output_path: Path,
    destination: Path,
) -> None:
    if service.key not in FACADE_CLASS_NAMES:
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(render_facade_module(service.key, generated_output_path))
