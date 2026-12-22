# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Post-generation patches for known spec/generator defects.

Every patch is registered in ``REGISTRY`` at the bottom of this module with an
id (``P-xx``), the service and file(s) it targets, a one-line reason, and an
upstream note saying when it can be deleted. ``run_patches`` applies them and
fails loudly — see ``website/docs/Contributing/Api-Version-Updates.md#patch-failures``
for the triage guide. ``python -m tools.generate_sdk --list-patches`` prints
the inventory.
"""

from __future__ import annotations

import ast
import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any

from ._compare import tree_digest
from ._normalize import SAND_EVENT_FIELD_TOKENIZED_TIMESTAMPS
from ._specs import ServiceSpec

ALERTS_SCENARIO_VALUE_PATCH_PATH = "models/extended_scenario_fired_event_rep.py"
SAND_SEARCH_RESPONSE_PATCH_PATH = "models/search_response.py"


class PatchError(RuntimeError):
    """A post-generation patch could not be applied.

    The message names the patch, why it exists, and how to fix the failure.
    """


@dataclass(frozen=True)
class Patch:
    """One registered post-generation patch.

    Attributes:
        id: Stable identifier (``P-xx``) used in error messages and docs.
        services: Service keys the patch applies to; empty = every service.
        targets: Files (relative to the generated tree) the patch rewrites;
            empty = the whole tree.
        reason: One line: why the patch exists (the defect it works around).
        upstream_note: Who should fix it upstream / when it can be deleted.
        apply: Callable taking the generated output path, and the service key
            as well when ``needs_service`` is set.
        needs_service: Pass the service key to ``apply``. For a whole-tree
            patch whose output differs by service.
    """

    id: str
    services: tuple[str, ...]
    targets: tuple[str, ...]
    reason: str
    upstream_note: str
    apply: Callable[..., None]
    needs_service: bool = False


def add_case_insensitive_enum_check(
    generated_output_path: Path,
    *,
    relative_path: str,
    type_name: str,
    values_name: str,
    check_name: str,
) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    original = file_path.read_text()
    if "normalized = value.upper()" in original:
        return

    replacement = (
        f"def {check_name}(value: str) -> {type_name}:\n"
        f"    if value in {values_name}:\n"
        f"        return cast({type_name}, value)\n"
        "    normalized = value.upper()\n"
        f"    if normalized in {values_name}:\n"
        f"        return cast({type_name}, normalized)\n"
        "    raise TypeError(\n"
        f'        f"Unexpected value {{value!r}}. Expected one of {{{values_name}!r}}"\n'
        "    )\n"
    )
    pattern = re.compile(
        rf"def {check_name}\(value: str\) -> {type_name}:\n"
        rf"    if value in {values_name}:\n"
        # 0.28 wrapped the value in cast(); 0.29.1 returns it bare.
        rf"        return (?:cast\({type_name}, value\)|value)\n"
        r"    raise TypeError\(\s*"
        rf'f"Unexpected value \{{value!r\}}\. Expected one of \{{{values_name}!r\}}"'
        r"\s*\)\n",
    )
    if not pattern.search(original):
        raise ValueError(f"Unexpected enum check layout in {file_path}")
    file_path.write_text(_with_cast_import(pattern.sub(replacement, original, count=1), file_path))


def _with_cast_import(source: str, file_path: Path) -> str:
    """Return ``source`` importing ``cast`` from ``typing``.

    openapi-python-client 0.29.1 dropped ``cast`` from the literal-enum template,
    so a patch that emits ``cast(...)`` must bring the import with it.
    """
    if _ENUM_IMPORT_LINE in source:
        return source
    if source.count(_BARE_ENUM_IMPORT_LINE) != 1:
        raise ValueError(f"Unexpected enum import layout in {file_path}")
    return source.replace(_BARE_ENUM_IMPORT_LINE, _ENUM_IMPORT_LINE, 1)


def add_default_accept_header(
    generated_output_path: Path, *, relative_path: str, accept_header: str
) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    original = file_path.read_text()
    accept_line = f'    headers["Accept"] = "{accept_header}"\n'
    if accept_line in original:
        return

    marker = "    headers: dict[str, Any] = {}\n"
    if marker in original:
        file_path.write_text(original.replace(marker, marker + accept_line, 1))
        return
    # An operation with no header parameters and no request body builds no
    # headers dict at all, so the dict is added just before ``_get_kwargs``
    # returns.
    kwargs_return = "    return _kwargs\n"
    if original.count(kwargs_return) != 1:
        raise ValueError(f"Unexpected generated headers layout in {file_path}")
    file_path.write_text(
        original.replace(
            kwargs_return,
            f'    _kwargs["headers"] = {{"Accept": "{accept_header}"}}\n' + kwargs_return,
            1,
        )
    )


def keep_declared_content_type(generated_output_path: Path, *, relative_path: str) -> None:
    """Let an operation's ``Content-Type`` header parameter win over its body media type.

    The generator sets the header from the parameter, then overwrites it with
    the body's declared media type, so the caller's value never reaches the
    wire. The body's type becomes the default instead.
    """
    file_path = generated_output_path / relative_path
    original = file_path.read_text()
    if 'headers["Content-Type"] = content_type\n' not in original:
        raise ValueError(f"Unexpected Content-Type parameter layout in {file_path}")
    pattern = re.compile(r'^(    )headers\["Content-Type"\] = ("[^"]*")\n', re.MULTILINE)
    rewritten, count = pattern.subn(r'\1headers.setdefault("Content-Type", \2)\n', original)
    if count != 1:
        raise ValueError(f"Unexpected body Content-Type layout in {file_path}: {count} match(es)")
    file_path.write_text(rewritten)


def strip_path_fragment(generated_output_path: Path, *, relative_path: str, path: str) -> None:
    """Drop the ``#fragment`` a spec appends to a path to list two operations on it.

    HTTP never sends a fragment, but httpx2 keeps it on ``request.url``, so it
    would reach logs, error messages and anything that compares request paths.
    """
    file_path = generated_output_path / relative_path
    original = file_path.read_text()
    bare, separator, _fragment = path.partition("#")
    if not separator:
        raise ValueError(f"{path!r} has no fragment to strip")
    old = f'"url": "{path}",'
    if original.count(old) != 1:
        raise ValueError(f"Unexpected url layout in {file_path}")
    file_path.write_text(original.replace(old, f'"url": "{bare}",', 1))


def patch_sand_search_response_visualizations(generated_output_path: Path) -> None:
    file_path = generated_output_path / SAND_SEARCH_RESPONSE_PATCH_PATH
    if not file_path.exists():
        return

    original = file_path.read_text()
    if "visualizations_iterable = (" in original:
        return

    old = (
        "        if _visualizations is not UNSET:\n"
        "            visualizations = []\n"
        "            for visualizations_item_data in _visualizations:\n"
    )
    new = (
        "        if _visualizations is not UNSET:\n"
        "            visualizations = []\n"
        "            visualizations_iterable = (\n"
        "                _visualizations.values()\n"
        "                if isinstance(_visualizations, Mapping)\n"
        "                else _visualizations\n"
        "            )\n"
        "            for visualizations_item_data in visualizations_iterable:\n"
    )
    if old not in original:
        raise ValueError(f"Unexpected generated block layout in {file_path}")
    file_path.write_text(original.replace(old, new, 1))


def add_future_annotations_imports(generated_output_path: Path) -> None:
    future_import = "from __future__ import annotations\n"
    for file_path in generated_output_path.rglob("*.py"):
        if file_path.name == "__init__.py":
            continue
        original = file_path.read_text()
        if future_import in original:
            continue
        file_path.write_text(future_import + "\n" + original)


def add_enum_value(
    generated_output_path: Path,
    *,
    relative_path: str,
    enum_value: str,
) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    original = file_path.read_text()
    quoted = f'"{enum_value}"'
    if quoted in original:
        return

    lines = original.splitlines()

    def insert_before_closing(
        line_list: list[str],
        *,
        opening_predicate: Any,
        closing_token: str,
    ) -> None:
        start_index = next(
            (index for index, line in enumerate(line_list) if opening_predicate(line)),
            None,
        )
        if start_index is None:
            raise ValueError(f"Unexpected enum layout in {file_path}")
        opening_line = line_list[start_index]
        opening_marker = "Literal[" if closing_token == "]" else "{"
        marker_index = opening_line.find(opening_marker)
        closing_index_on_line = opening_line.rfind(closing_token)
        if marker_index != -1 and closing_index_on_line > marker_index:
            prefix = opening_line[:closing_index_on_line].rstrip()
            if prefix.endswith(opening_marker):
                updated_prefix = f"{prefix}{quoted}"
            else:
                updated_prefix = f"{prefix}, {quoted}"
            line_list[start_index] = f"{updated_prefix}{opening_line[closing_index_on_line:]}"
            return
        closing_index = next(
            (
                index
                for index in range(start_index + 1, len(line_list))
                if line_list[index].strip() == closing_token
            ),
            None,
        )
        if closing_index is None:
            raise ValueError(f"Unexpected enum layout in {file_path}")

        previous_index = closing_index - 1
        if not line_list[previous_index].rstrip().endswith(","):
            line_list[previous_index] = f"{line_list[previous_index]},"
        line_list.insert(closing_index, f"    {quoted}")

    insert_before_closing(
        lines,
        opening_predicate=lambda line: " = Literal[" in line,
        closing_token="]",
    )
    insert_before_closing(
        lines,
        opening_predicate=lambda line: ": set[" in line and "= {" in line,
        closing_token="}",
    )
    file_path.write_text("\n".join(lines) + "\n")


def replace_generated_block(
    generated_output_path: Path, *, relative_path: str, old: str, new: str
) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    original = file_path.read_text()
    if new in original:
        return
    if old not in original:
        raise ValueError(f"Unexpected generated block layout in {file_path}")
    file_path.write_text(original.replace(old, new))


def _line_start_offsets(source: str) -> list[int]:
    offsets = [0]
    for index, char in enumerate(source):
        if char == "\n":
            offsets.append(index + 1)
    return offsets


def _node_source_span(node: ast.AST, line_offsets: list[int]) -> tuple[int, int]:
    if node.lineno is None or node.end_lineno is None:
        raise ValueError("AST node is missing location information")
    return (
        line_offsets[node.lineno - 1] + node.col_offset,
        line_offsets[node.end_lineno - 1] + node.end_col_offset,
    )


def _subscript_key_name(node: ast.Subscript) -> str | None:
    slice_node = node.slice
    if isinstance(slice_node, ast.Constant) and isinstance(slice_node.value, str):
        return slice_node.value
    return None


def _content_type_literal(node: ast.AST) -> str | None:
    try:
        literal = ast.literal_eval(node)
    except Exception:
        return None
    return literal if isinstance(literal, str) else None


def _body_type_name(test: ast.expr, source: str) -> str | None:
    if not isinstance(test, ast.Call):
        return None
    if not isinstance(test.func, ast.Name) or test.func.id != "isinstance":
        return None
    if len(test.args) != 2:
        return None
    subject, body_type = test.args
    if not isinstance(subject, ast.Name) or subject.id != "body":
        return None
    segment = ast.get_source_segment(source, body_type)
    if not segment:
        return None
    return segment.strip()


def _branch_assignments(branch: ast.If) -> tuple[ast.Assign | None, ast.Assign | None]:
    json_assign: ast.Assign | None = None
    content_type_assign: ast.Assign | None = None
    for child in ast.walk(branch):
        if not isinstance(child, ast.Assign) or len(child.targets) != 1:
            continue
        target = child.targets[0]
        if not isinstance(target, ast.Subscript) or not isinstance(target.value, ast.Name):
            continue
        key_name = _subscript_key_name(target)
        if target.value.id == "_kwargs" and key_name == "json":
            json_assign = child
        if target.value.id == "headers" and key_name == "Content-Type":
            content_type_assign = child
    return json_assign, content_type_assign


@dataclass(frozen=True)
class _RequestBodyBranch:
    node: ast.If
    body_type: str
    body_index: int
    content_type: str
    branch_span: tuple[int, int]
    content_type_span: tuple[int, int]


def _request_body_branches(
    *,
    source: str,
    function_node: ast.FunctionDef | ast.AsyncFunctionDef,
    file_label: str,
) -> list[_RequestBodyBranch]:
    line_offsets = _line_start_offsets(source)
    branches: list[_RequestBodyBranch] = []
    for body_index, statement in enumerate(function_node.body):
        if not isinstance(statement, ast.If):
            continue
        body_type = _body_type_name(statement.test, source)
        if body_type is None:
            continue
        json_assign, content_type_assign = _branch_assignments(statement)
        if json_assign is None or content_type_assign is None:
            continue
        content_type = _content_type_literal(content_type_assign.value)
        if content_type is None:
            raise ValueError(
                f"Unexpected _get_kwargs content-type assignment in {file_label}: "
                f"branch for {body_type!r} does not assign a string literal"
            )
        branches.append(
            _RequestBodyBranch(
                node=statement,
                body_type=body_type,
                body_index=body_index,
                content_type=content_type,
                branch_span=_node_source_span(statement, line_offsets),
                content_type_span=_node_source_span(content_type_assign.value, line_offsets),
            )
        )
    return branches


def _replace_span(source: str, span: tuple[int, int], replacement: str) -> str:
    start, end = span
    return source[:start] + replacement + source[end:]


def _replace_branch_content_type(
    source: str,
    branch: _RequestBodyBranch,
    *,
    content_type: str,
) -> str:
    literal = repr(content_type)
    return _replace_span(source, branch.content_type_span, literal)


def _prefer_request_content_type_in_source(
    source: str,
    *,
    content_type: str,
    file_label: str,
) -> str:
    module = ast.parse(source)
    get_kwargs = next(
        (
            node
            for node in module.body
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
            and node.name == "_get_kwargs"
        ),
        None,
    )
    if get_kwargs is None:
        raise ValueError(f"Expected _get_kwargs in {file_label}")

    branches = _request_body_branches(
        source=source,
        function_node=get_kwargs,
        file_label=file_label,
    )
    if not branches:
        raise ValueError(f"Expected request-body branches in _get_kwargs for {file_label}")

    by_type: dict[str, list[_RequestBodyBranch]] = {}
    for branch in branches:
        by_type.setdefault(branch.body_type, []).append(branch)

    target_groups = [
        group
        for group in by_type.values()
        if any(branch.content_type == content_type for branch in group)
        or any(branch.content_type == "application/json" for branch in group)
    ]
    if not target_groups:
        raise ValueError(
            "Expected a request-body branch using "
            f"{content_type!r} or 'application/json' in {file_label}"
        )
    if len(target_groups) > 1:
        ambiguous = ", ".join(sorted(group[0].body_type for group in target_groups))
        raise ValueError(
            f"Ambiguous request-body branches for {content_type!r} in {file_label}: {ambiguous}"
        )

    group = sorted(target_groups[0], key=lambda branch: branch.body_index)
    kept_branch = next(
        (branch for branch in group if branch.content_type == content_type),
        next((branch for branch in group if branch.content_type != "application/json"), group[0]),
    )

    updated_source = source
    if len(group) > 1:
        expected_indexes = list(range(group[0].body_index, group[0].body_index + len(group)))
        actual_indexes = [branch.body_index for branch in group]
        if actual_indexes != expected_indexes:
            raise ValueError(
                "Expected duplicate request-body branches to be contiguous in "
                f"_get_kwargs for {file_label}"
            )

        kept_source = source[kept_branch.branch_span[0] : kept_branch.branch_span[1]]
        if kept_branch.content_type != content_type:
            relative_span = (
                kept_branch.content_type_span[0] - kept_branch.branch_span[0],
                kept_branch.content_type_span[1] - kept_branch.branch_span[0],
            )
            kept_source = _replace_span(kept_source, relative_span, repr(content_type))
        updated_source = _replace_span(
            source,
            (group[0].branch_span[0], group[-1].branch_span[1]),
            kept_source,
        )
    elif kept_branch.content_type != content_type:
        updated_source = _replace_branch_content_type(
            updated_source,
            kept_branch,
            content_type=content_type,
        )

    updated_module = ast.parse(updated_source)
    updated_get_kwargs = next(
        (
            node
            for node in updated_module.body
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
            and node.name == "_get_kwargs"
        ),
        None,
    )
    if updated_get_kwargs is None:
        raise ValueError(f"Expected _get_kwargs after request-content-type rewrite in {file_label}")

    updated_branches = _request_body_branches(
        source=updated_source,
        function_node=updated_get_kwargs,
        file_label=file_label,
    )
    updated_group = [
        branch for branch in updated_branches if branch.body_type == group[0].body_type
    ]
    if not any(branch.content_type == content_type for branch in updated_group):
        raise ValueError(
            f"Failed to preserve preferred request content type {content_type!r} in {file_label}"
        )
    # `application/json` may itself be the preferred type (P-51..P-53), in
    # which case it is the branch kept, not a fallback to remove.
    if content_type != "application/json" and any(
        branch.content_type == "application/json" for branch in updated_group
    ):
        raise ValueError(
            f"Failed to remove application/json fallback for {group[0].body_type!r} in {file_label}"
        )
    if len(updated_group) != 1:
        raise ValueError(
            f"Expected one request-body branch for {group[0].body_type!r} after the rewrite "
            f"in {file_label}, found {len(updated_group)}"
        )
    return updated_source


def request_content_type_winners(generated_output_path: Path) -> dict[str, str]:
    """Map each operation with several branches on one body type to the one that wins.

    The generator emits one ``isinstance`` branch per request media type,
    and when a spec declares several media types for one schema the branches
    share a body type and the last one wins. That winner is what the wire
    carries, and a spec refresh can move it without any test noticing. The
    mapping is keyed by the operation file relative to the generated tree and
    lists only files where more than one branch competes.

    Args:
        generated_output_path: Root of one service's generated tree.

    Returns:
        ``{relative file path: winning Content-Type}`` for every contested file.
    """
    winners: dict[str, str] = {}
    api_root = generated_output_path / "api"
    if not api_root.is_dir():
        return winners
    for file_path in sorted(api_root.rglob("*.py")):
        if file_path.name == "__init__.py":
            continue
        source = file_path.read_text()
        module = ast.parse(source)
        get_kwargs = next(
            (
                node
                for node in module.body
                if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
                and node.name == "_get_kwargs"
            ),
            None,
        )
        if get_kwargs is None:
            continue
        branches = _request_body_branches(
            source=source, function_node=get_kwargs, file_label=str(file_path)
        )
        by_type: dict[str, list[_RequestBodyBranch]] = {}
        for branch in branches:
            by_type.setdefault(branch.body_type, []).append(branch)
        contested = [group for group in by_type.values() if len(group) > 1]
        if not contested:
            continue
        relative = file_path.relative_to(generated_output_path).as_posix()
        for group in contested:
            last = max(group, key=lambda branch: branch.body_index)
            key = relative if len(contested) == 1 else f"{relative}#{group[0].body_type}"
            winners[key] = last.content_type
    return winners


def prefer_generated_request_content_type(
    generated_output_path: Path,
    *,
    relative_path: str,
    content_type: str,
) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    original = file_path.read_text()
    if (
        f'headers["Content-Type"] = "{content_type}"' in original
        and 'headers["Content-Type"] = "application/json"' not in original
    ):
        return
    updated = _prefer_request_content_type_in_source(
        original,
        content_type=content_type,
        file_label=str(file_path),
    )
    if updated == original:
        return
    file_path.write_text(updated)


def patch_extended_scenario_fired_event_value(
    generated_output_path: Path,
    *,
    relative_path: str = ALERTS_SCENARIO_VALUE_PATCH_PATH,
    value_model: str = "ExtendedScenarioFiredEventRepValue",
) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    updated = file_path.read_text()

    if "elif isinstance(_value, dict):" not in updated:
        from_dict_pattern = re.compile(
            r'(?P<indent>\s+)_value = d\.pop\("value", UNSET\)\n'
            rf"(?P=indent)value: {value_model} \| Unset\n"
            r"(?P=indent)if isinstance\(_value, Unset\):\n"
            r"(?P=indent)    value = UNSET\n"
            r"(?P=indent)else:\n"
            rf"(?P=indent)    value = {value_model}\.from_dict\(_value\)\n"
        )
        from_dict_replacement = (
            r'\g<indent>_value = d.pop("value", UNSET)'
            "\n"
            rf"\g<indent>value: {value_model} | Any | Unset"
            "\n"
            r"\g<indent>if isinstance(_value, Unset):"
            "\n"
            r"\g<indent>    value = UNSET"
            "\n"
            r"\g<indent>elif isinstance(_value, dict):"
            "\n"
            rf"\g<indent>    value = {value_model}.from_dict(_value)"
            "\n"
            r"\g<indent>else:"
            "\n"
            r"\g<indent>    value = _value"
            "\n"
        )
        if not from_dict_pattern.search(updated):
            raise ValueError(f"Unexpected generated block layout in {file_path}")
        updated = from_dict_pattern.sub(from_dict_replacement, updated, count=1)

    if 'if hasattr(self.value, "to_dict"):' not in updated:
        to_dict_pattern = re.compile(
            r"(?P<indent>\s+)value: dict\[str, Any\] \| Unset = UNSET\n"
            r"(?P=indent)if not isinstance\(self\.value, Unset\):\n"
            r"(?P=indent)    value = self\.value\.to_dict\(\)\n"
        )
        to_dict_replacement = (
            r"\g<indent>value: dict[str, Any] | Any | Unset = UNSET"
            "\n"
            r"\g<indent>if not isinstance(self.value, Unset):"
            "\n"
            r'\g<indent>    if hasattr(self.value, "to_dict"):'
            "\n"
            r"\g<indent>        value = self.value.to_dict()"
            "\n"
            r"\g<indent>    elif isinstance(self.value, Mapping):"
            "\n"
            r"\g<indent>        value = dict(self.value)"
            "\n"
            r"\g<indent>    else:"
            "\n"
            r"\g<indent>        value = self.value"
            "\n"
        )
        if not to_dict_pattern.search(updated):
            raise ValueError(f"Unexpected generated block layout in {file_path}")
        updated = to_dict_pattern.sub(to_dict_replacement, updated, count=1)

    if "from collections.abc import Mapping" not in updated:
        updated = updated.replace(
            "from typing import ",
            "from collections.abc import Mapping\nfrom typing import ",
            1,
        )

    file_path.write_text(updated)


def patch_disposition_request_serialization(generated_output_path: Path) -> None:
    file_path = generated_output_path / "models/disposition_request.py"
    if not file_path.exists():
        return

    original = file_path.read_text()
    if 'if hasattr(scenario_fired_event_dispositions_item_data, "to_dict"):' in original:
        return

    start_marker = (
        "        scenario_fired_event_dispositions: list[dict[str, Any]] | Unset = UNSET\n"
    )
    end_marker = "\n        prompt_for_sfe_reason_flag = self.prompt_for_sfe_reason_flag\n"
    start_index = original.find(start_marker)
    end_index = original.find(end_marker, start_index)
    if start_index == -1 or end_index == -1:
        raise ValueError(f"Unexpected generated block layout in {file_path}")
    replacement = (
        "        scenario_fired_event_dispositions: list[dict[str, Any] | Any] | Unset = UNSET\n"
        "        if not isinstance(self.scenario_fired_event_dispositions, Unset):\n"
        "            scenario_fired_event_dispositions = []\n"
        "            for (\n"
        "                scenario_fired_event_dispositions_item_data\n"
        "            ) in self.scenario_fired_event_dispositions:\n"
        '                if hasattr(scenario_fired_event_dispositions_item_data, "to_dict"):\n'
        "                    scenario_fired_event_dispositions_item = (\n"
        "                        scenario_fired_event_dispositions_item_data.to_dict()\n"
        "                    )\n"
        "                elif isinstance(scenario_fired_event_dispositions_item_data, Mapping):\n"
        "                    scenario_fired_event_dispositions_item = dict(\n"
        "                        scenario_fired_event_dispositions_item_data\n"
        "                    )\n"
        "                else:\n"
        "                    scenario_fired_event_dispositions_item = (\n"
        "                        scenario_fired_event_dispositions_item_data\n"
        "                    )\n"
        "                scenario_fired_event_dispositions.append(\n"
        "                    scenario_fired_event_dispositions_item\n"
        "                )\n"
    )
    file_path.write_text(original[:start_index] + replacement + original[end_index:])


def allow_empty_json_response(
    generated_output_path: Path,
    *,
    relative_path: str,
    status_code: int,
) -> None:
    old = (
        f"    if response.status_code == {status_code}:\n"
        f"        response_{status_code} = response.json()\n"
        f"        return response_{status_code}\n"
    )
    new = (
        f"    if response.status_code == {status_code}:\n"
        "        if not response.content or not response.content.strip():\n"
        "            return None\n"
        f"        response_{status_code} = response.json()\n"
        f"        return response_{status_code}\n"
    )
    replace_generated_block(generated_output_path, relative_path=relative_path, old=old, new=new)


def patch_list_isinstance_checks(generated_output_path: Path, *, relative_path: str) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    original = file_path.read_text()
    updated = re.sub(
        r"if isinstance\(body, list\[[^\]]+\]\):",
        "if isinstance(body, list):",
        original,
    )
    updated = re.sub(
        r"if isinstance\(\s*body,\s*list\[[^\]]+\],\s*\):",
        "if isinstance(body, list):",
        updated,
        flags=re.MULTILINE,
    )
    if updated != original:
        file_path.write_text(updated)


def patch_alerting_events_create_response(generated_output_path: Path) -> None:
    file_path = (
        generated_output_path / "api/alerting_events/create_alerting_events_from_flat_and_nested.py"
    )
    if not file_path.exists():
        return

    original = file_path.read_text()
    updated = original.replace(
        "    if response.status_code == 200:\n",
        "    if response.status_code in {200, 201}:\n",
        1,
    )
    if updated == original:
        raise ValueError(f"Unexpected generated response layout in {file_path}")
    file_path.write_text(updated)


def add_error_response_helper(
    generated_output_path: Path,
    *,
    relative_path: str,
    status_codes: tuple[int, ...],
) -> None:
    # An empty error body used to parse to None, which the workflow layer reads
    # as success. A rejected claim, completion or definition update with no body then
    # returned normally, and `complete(document_field_values=...)` went on to patch the
    # document. An empty body now parses to an Error2 that carries the real status.
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    updated = file_path.read_text()
    if "_parse_error_response(response)" not in updated:
        if "import xml.etree.ElementTree as ET\n" not in updated:
            updated = updated.replace(
                "from http import HTTPStatus\n",
                "from http import HTTPStatus\nimport xml.etree.ElementTree as ET\n",
                1,
            )
        helper = (
            "\n\n"
            "def _parse_error_response(response: httpx2.Response) -> Error2:\n"
            "    if not response.content or not response.content.strip():\n"
            "        return Error2(\n"
            "            http_status_code=response.status_code,\n"
            "            version=2,\n"
            '            message=f"HTTP {response.status_code}",\n'
            "        )\n"
            "    try:\n"
            "        payload = response.json()\n"
            "    except ValueError:\n"
            "        content = response.text.strip()\n"
            "        try:\n"
            "            root = ET.fromstring(content)\n"
            "        except ET.ParseError:\n"
            "            root = None\n"
            "        if root is not None:\n"
            "            details = [\n"
            "                detail.text.strip()\n"
            '                for detail in root.findall("./details/detail")\n'
            "                if detail.text and detail.text.strip()\n"
            "            ]\n"
            '            version_text = root.findtext("version")\n'
            "            try:\n"
            "                version = int(version_text) if version_text is not None else 2\n"
            "            except ValueError:\n"
            "                version = 2\n"
            '            error_code_text = root.attrib.get("errorCode")\n'
            "            try:\n"
            "                error_code = (\n"
            "                    int(error_code_text) if error_code_text is not None else 0\n"
            "                )\n"
            "            except ValueError:\n"
            "                error_code = 0\n"
            "            return Error2(\n"
            "                http_status_code=response.status_code,\n"
            "                version=version,\n"
            '                message=(root.findtext("message") or content)[:512],\n'
            '                id=root.attrib.get("id", ""),\n'
            "                error_code=error_code,\n"
            "                details=details,\n"
            "            )\n"
            "        return Error2(\n"
            "            http_status_code=response.status_code,\n"
            "            version=2,\n"
            '            message=content[:512] or f"HTTP {response.status_code}",\n'
            "        )\n"
            "    return Error2.from_dict(payload)\n"
        )
        updated = updated.replace("\n\ndef _get_kwargs(\n", helper + "\n\ndef _get_kwargs(\n", 1)

    for status_code in status_codes:
        old = f"        response_{status_code} = Error2.from_dict(response.json())\n"
        new = f"        response_{status_code} = _parse_error_response(response)\n"
        if old in updated:
            updated = updated.replace(old, new)
            continue
        marker = f"    if response.status_code == {status_code}:\n"
        if marker in updated:
            continue
        insertion_point = "    if client.raise_on_unexpected_status:\n"
        block = (
            f"    if response.status_code == {status_code}:\n"
            f"        response_{status_code} = _parse_error_response(response)\n\n"
            f"        return response_{status_code}\n\n"
        )
        updated = updated.replace(insertion_point, block + insertion_point, 1)

    file_path.write_text(updated)


def add_error_status_case(
    generated_output_path: Path,
    *,
    relative_path: str,
    status_code: int,
) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    original = file_path.read_text()
    marker = f"    if response.status_code == {status_code}:\n"
    if marker in original:
        return

    insertion_point = "    if client.raise_on_unexpected_status:\n"
    block = (
        f"    if response.status_code == {status_code}:\n"
        f"        response_{status_code} = Error2.from_dict(response.json())\n\n"
        f"        return response_{status_code}\n\n"
    )
    if insertion_point not in original:
        raise ValueError(f"Unexpected generated response layout in {file_path}")
    file_path.write_text(original.replace(insertion_point, block + insertion_point, 1))


def add_success_status_case(
    generated_output_path: Path,
    *,
    relative_path: str,
    status_code: int,
    documented_status_code: int,
    model_name: str,
) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    original = file_path.read_text()
    marker = f"    if response.status_code == {status_code}:\n"
    if marker in original:
        return

    insertion_point = f"    if response.status_code == {documented_status_code}:\n"
    block = (
        f"    if response.status_code == {status_code}:\n"
        f"        response_{status_code} = {model_name}.from_dict(response.json())\n\n"
        f"        return response_{status_code}\n\n"
    )
    if insertion_point not in original:
        raise ValueError(f"Unexpected generated response layout in {file_path}")
    file_path.write_text(original.replace(insertion_point, block + insertion_point, 1))


def replace_content_type_literal(
    generated_output_path: Path,
    *,
    relative_path: str,
    old: str,
    new: str,
) -> None:
    file_path = generated_output_path / relative_path
    if not file_path.exists():
        return

    original = file_path.read_text()
    if new in original:
        return
    if old not in original:
        raise ValueError(f"Unexpected generated content-type layout in {file_path}")
    file_path.write_text(original.replace(old, new))


# ---------------------------------------------------------------------------
# P-46: response-parsing guard
# ---------------------------------------------------------------------------

_PARSE_GUARD_MARKER = "def checked_parse("

_PARSE_GUARD_IMPORTS = """from http import HTTPStatus
from typing import Any

from .types import Unset

"""

_PARSE_GUARD_HELPERS = '''class MalformedResponse(Exception):
    """Raised when a response body cannot be read as the shape the spec documents."""

    def __init__(self, status_code: int, content: bytes):
        self.status_code = status_code
        self.content = content

        super().__init__(f"Malformed response body for status code: {status_code}")


def response_status(response: Any) -> Any:
    """Return the response status, tolerating codes outside the HTTPStatus enum.

    Proxies and CDNs answer with codes such as 499 or 520 that HTTPStatus does
    not know, and constructing the enum for them raises ValueError before any
    parsing happens.
    """
    try:
        return HTTPStatus(response.status_code)
    except ValueError:
        return response.status_code


def _with_status(parsed: Any, response: Any) -> Any:
    """Fill in the HTTP status when the error body left it out."""
    current = getattr(parsed, "http_status_code", None)
    if current is not None and not isinstance(current, Unset):
        return parsed
    if hasattr(parsed, "http_status_code"):
        parsed.http_status_code = response.status_code
        return parsed
    extra = getattr(parsed, "additional_properties", None)
    if isinstance(extra, dict):
        extra.setdefault("httpStatusCode", response.status_code)
    return parsed


def parse_error_model(model: Any, response: Any, parse: Any = None) -> Any:
    """Build a documented error model from a body that may not match it.

    Services answer with proxy HTML, an empty body, or an error object missing
    fields the spec marks required. Returning the documented model anyway keeps
    404-tolerant callers working and carries the real status up to the SDK.
    ``parse`` is the generated union parser for a status documented with
    several error models; it is tried first on an object body, and ``model``
    is the first member of that union, used when it fails.
    """
    try:
        payload = response.json()
    except ValueError:
        payload = None
    if isinstance(payload, dict):
        if parse is not None:
            try:
                return _with_status(parse(payload), response)
            except Exception:
                pass
        candidates = (
            payload,
            {"httpStatusCode": response.status_code, "version": 2, **payload},
        )
        for candidate in candidates:
            try:
                return _with_status(model.from_dict(candidate), response)
            except Exception:
                continue
    text = response.text.strip() if response.content else ""
    fallback: dict[str, Any] = {
        "httpStatusCode": response.status_code,
        "version": 2,
        "message": text[:512] or f"HTTP {response.status_code}",
    }
    if text:
        fallback["details"] = [text[:512]]
    try:
        return _with_status(model.from_dict(fallback), response)
    except Exception as exc:
        raise UnexpectedStatus(response.status_code, response.content) from exc


def checked_parse(parse: Any, *, client: Any, response: Any) -> Any:
    """Run a generated response parser without letting its failures escape raw.

    A body that cannot be read is a failure of the response contract, not a
    programming error in the caller: below 400 it becomes MalformedResponse,
    and at 400 or above it becomes the undocumented-status error the client is
    already configured to raise.
    """
    # The stand-in response of an SDK preview parses to nothing. Keyed on
    # a plain string so this module imports nothing from the handwritten package.
    if getattr(response, "extensions", {}).get("sasvi_preview_stub"):
        return None
    try:
        return parse(client=client, response=response)
    except (MalformedResponse, UnexpectedStatus):
        raise
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as exc:
        if response.status_code >= 400:
            if getattr(client, "raise_on_unexpected_status", False):
                raise UnexpectedStatus(response.status_code, response.content) from exc
            return None
        raise MalformedResponse(response.status_code, response.content) from exc


__all__ = [
    "MalformedResponse",
    "UnexpectedStatus",
    "checked_parse",
    "parse_error_model",
    "response_status",
]
'''

_BUILD_RESPONSE_OLD = """        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
"""

_BUILD_RESPONSE_NEW = """        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
"""

# Data Hub v12 documents FieldDeletionError (DH3353, blocking field references)
# on the field-deletion operations' 400.
_ERROR_MODEL_NAMES = frozenset({
    "Error2",
    "ErrorResponse",
    "FieldDeletionError",
    "SasError",
    "ValidationFailure",
})

_ERROR_BRANCH_PATTERN = re.compile(
    r"^(?P<indent>\s+)response_(?P<status>[45]\d{2}) = "
    r"(?P<model>[A-Za-z_0-9]+)\.from_dict\(response\.json\(\)\)$",
    re.MULTILINE,
)

# A status documented with several error models is parsed by an
# inner `_parse_response_<status>(data)` union function over `response.json()`,
# which the single-model rewrite above never matched. An empty or HTML
# documented 400 then raised instead of returning the error model.
_UNION_PARSER_PATTERN = re.compile(
    r"^\s+def _parse_response_(?P<status>[45]\d{2})\(\s*data: object,?\s*\)\s*->\s*"
    r"(?P<model>[A-Za-z_0-9]+)\b",
    re.MULTILINE,
)
_UNION_BRANCH_PATTERN = re.compile(
    r"^(?P<indent>\s+)response_(?P<status>[45]\d{2}) = "
    r"_parse_response_(?P=status)\(response\.json\(\)\)$",
    re.MULTILINE,
)


def _guard_generated_errors_module(errors_path: Path) -> None:
    source = errors_path.read_text()
    if _PARSE_GUARD_MARKER in source:
        return
    future_import = "from __future__ import annotations\n"
    if future_import not in source:
        raise ValueError(f"Missing __future__ import in {errors_path}")
    source = source.replace(future_import, future_import + "\n" + _PARSE_GUARD_IMPORTS, 1)
    old_all = '__all__ = ["UnexpectedStatus"]\n'
    if old_all not in source:
        raise ValueError(f"Unexpected __all__ layout in {errors_path}")
    errors_path.write_text(source.replace(old_all, _PARSE_GUARD_HELPERS, 1))


def _guard_generated_operation(file_path: Path) -> None:
    source = file_path.read_text()
    if _PARSE_GUARD_MARKER.replace("def ", "errors.") in source:
        return
    if source.count(_BUILD_RESPONSE_OLD) != 1:
        raise ValueError(f"Unexpected _build_response layout in {file_path}")
    source = source.replace(_BUILD_RESPONSE_OLD, _BUILD_RESPONSE_NEW, 1)

    def _rewrite(match: re.Match[str]) -> str:
        model = match.group("model")
        if model not in _ERROR_MODEL_NAMES:
            raise ValueError(
                f"Unknown error model {model!r} on status {match.group('status')} in {file_path}"
            )
        return (
            f"{match.group('indent')}response_{match.group('status')} = "
            f"errors.parse_error_model({model}, response)"
        )

    source = _ERROR_BRANCH_PATTERN.sub(_rewrite, source)

    union_models = {
        match.group("status"): match.group("model")
        for match in _UNION_PARSER_PATTERN.finditer(source)
    }

    def _rewrite_union(match: re.Match[str]) -> str:
        status = match.group("status")
        model = union_models.get(status)
        if model is None or model not in _ERROR_MODEL_NAMES:
            raise ValueError(
                f"Unknown error model {model!r} on union status {status} in {file_path}"
            )
        return (
            f"{match.group('indent')}response_{status} = "
            f"errors.parse_error_model({model}, response, parse=_parse_response_{status})"
        )

    file_path.write_text(_UNION_BRANCH_PATTERN.sub(_rewrite_union, source))


def guard_generated_parsing(generated_output_path: Path) -> None:
    """Make every generated parser fail in a way the SDK can type.

    Three failure modes escaped the generated layer as bare Python exceptions:
    a status outside the HTTPStatus enum crashed ``_build_response``, an error
    body that was HTML or empty raised JSONDecodeError, and an error object
    missing a spec-required field raised KeyError. Callers saw ValueError or
    KeyError where the SDK promised a typed error.

    Args:
        generated_output_path: Root of one service's generated tree.

    Raises:
        ValueError: When the generated layout no longer matches what the patch
            rewrites, or an unknown model appears in a 4xx/5xx branch.
    """
    errors_path = generated_output_path / "errors.py"
    if not errors_path.exists():
        raise ValueError(f"No errors module in {generated_output_path}")
    _guard_generated_errors_module(errors_path)
    for file_path in sorted((generated_output_path / "api").rglob("*.py")):
        if file_path.name == "__init__.py":
            continue
        _guard_generated_operation(file_path)


# ---------------------------------------------------------------------------
# P-47: tolerate response drift
# ---------------------------------------------------------------------------

_TOLERANT_MODULE = "_tolerant.py"

_TOLERANT_SOURCE = '''"""Helpers that let a generated parser survive a value the spec does not know.

Written by tools/generate_sdk (P-47). This module imports nothing from
the handwritten ``sasvi`` package: the dependency runs one way.
"""

from __future__ import annotations

import logging
import threading

from .types import UNSET, Unset

_LOGGER = logging.getLogger(__name__)
_LOCK = threading.Lock()
_SEEN: set[tuple[str, str, str]] = set()
_SEEN_LIMIT = 1024


def _first_sighting(kind: str, name: str, rendered: str) -> bool:
    """Return True the first time a key is seen, and False once the set is full."""
    key = (kind, name, rendered)
    with _LOCK:
        if key in _SEEN or len(_SEEN) >= _SEEN_LIMIT:
            return False
        _SEEN.add(key)
        full = len(_SEEN) == _SEEN_LIMIT
    if full:
        _LOGGER.warning(
            "Response drift log is full after %d distinct entries; "
            "later unknown values are accepted without a log line",
            _SEEN_LIMIT,
        )
    return True


def unknown_enum(enum_name: str, value: object) -> str:
    """Accept an enum value the spec does not list, and say so once.

    One unknown value used to fail the whole response, so a tenant one release
    ahead of the spec broke every listing that contained it. The raw value is
    returned unchanged. ``repr`` keeps control characters out of the log line.
    """
    rendered = repr(value)[:80]
    if _first_sighting("enum", enum_name, rendered):
        _LOGGER.warning(
            "Response carries %s value %s that the API spec does not list; "
            "the SDK passes it through unchanged",
            enum_name,
            rendered,
        )
    return value  # type: ignore[return-value]


def null_as_unset(model_name: str, key: str) -> Unset:
    """Read an explicit null on a key the spec calls non-null as an absent key."""
    if _first_sighting("null", model_name, key):
        _LOGGER.debug(
            "Response carries null for %s.%s, which the API spec calls non-null; "
            "the SDK reads it as absent",
            model_name,
            key,
        )
    return UNSET


__all__ = ["null_as_unset", "unknown_enum"]
'''

_ENUM_CHECK_PATTERN = re.compile(
    # ruff wraps the signature when the enum name is long. Integer enums, such as
    # Data Hub's FieldDeletionError.version, take `value: int`.
    r"^(?P<head>def check_\w+\(\s*value: (?:str|int),?\s*\) -> (?P<type>\w+):\n"
    r"(?:    .*\n)+?)"
    r"    raise TypeError\(\s*"
    r'f"Unexpected value \{value!r\}\. Expected one of \{\w+!r\}"'
    r"\s*\)\n",
    re.MULTILINE,
)
_ENUM_IMPORT_LINE = "from typing import Literal, cast\n"
_BARE_ENUM_IMPORT_LINE = "from typing import Literal\n"
_TOLERANT_ENUM_IMPORT = "from .._tolerant import unknown_enum\n"
_TOLERANT_MODEL_IMPORT = "from .._tolerant import null_as_unset\n"
_TYPES_IMPORT_PATTERN = re.compile(r"^from \.\.types import .*$", re.MULTILINE)
_OPTIONAL_POP_PATTERN = re.compile(
    r'^(?P<pop>(?P<indent>[ ]+)(?P<name>\w+) = d\.pop\(\s*"(?P<key>[^"]+)", UNSET\s*\)\n)'
    r"(?=(?P<next>.*)$)",
    re.MULTILINE,
)
_REQUIRED_LIST_POP_PATTERN = re.compile(
    r'^(?P<indent>[ ]+)(?P<name>_\w+) = d\.pop\("(?P<key>[^"]+)"\)\n(?P=indent)for ',
    re.MULTILINE,
)

# Per service: check functions, typed optional pops, required list pops. About
# half of what the 2026-09 specs produce (161, 823 and 26 across the trees).
# Below the floor the generated layout has changed and the patch is matching
# almost nothing, which would bring the crash back without anyone noticing.
_TOLERANCE_FLOORS: dict[str, tuple[int, int, int]] = {
    "alerts": (30, 90, 0),
    "datahub": (25, 120, 12),
    "files": (1, 10, 1),
    "folders": (0, 15, 1),
    "sand": (18, 130, 0),
    "saslogon": (0, 2, 0),
    "transport": (0, 3, 0),
    "workflows": (2, 30, 0),
}

# Hard rule 4: a SAS Logon response body can hold a token, and the text of a
# parse failure can quote the value it choked on.
_REASON_REDACTED_SERVICES = frozenset({"saslogon"})

_MALFORMED_CLASS_OLD = """    def __init__(self, status_code: int, content: bytes):
        self.status_code = status_code
        self.content = content

        super().__init__(f"Malformed response body for status code: {status_code}")


def response_status("""

_MALFORMED_CLASS_NEW = '''    def __init__(
        self,
        status_code: int,
        content: bytes,
        reason: str = "",
        model_path: str = "",
        content_type: str = "",
        etag: str = "",
    ):
        self.status_code = status_code
        self.content = content
        self.reason = reason
        self.model_path = model_path
        # Only the media type and the entity tag, never the other headers: a
        # Set-Cookie must not ride on an exception that can be logged or pickled.
        self.content_type = content_type
        self.etag = etag

        super().__init__(f"Malformed response body for status code: {status_code}")

    def __reduce__(self) -> tuple[Any, ...]:
        return (
            type(self),
            (
                self.status_code,
                self.content,
                self.reason,
                self.model_path,
                self.content_type,
                self.etag,
            ),
        )


def _model_path(exc: BaseException) -> str:
    """Name the models being parsed when ``exc`` was raised, outermost first."""
    names: list[str] = []
    traceback = exc.__traceback__
    while traceback is not None:
        frame = traceback.tb_frame
        if frame.f_code.co_name == "from_dict":
            name = getattr(frame.f_locals.get("cls"), "__name__", None)
            if isinstance(name, str):
                names.append(name)
        traceback = traceback.tb_next
    return " > ".join(names)


def response_status('''

_MALFORMED_RAISE_OLD = (
    "        raise MalformedResponse(response.status_code, response.content) from exc\n"
)

_MALFORMED_RAISE_WITH_REASON = """        raise MalformedResponse(
            response.status_code,
            response.content,
            reason=f"{type(exc).__name__}: {exc}"[:300],
            model_path=_model_path(exc),
            content_type=response.headers.get("Content-Type", ""),
            etag=response.headers.get("ETag", ""),
        ) from exc
"""

_MALFORMED_RAISE_WITHOUT_REASON = """\
        # No reason here: the exception text can quote a body that holds a token.
        raise MalformedResponse(
            response.status_code,
            response.content,
            model_path=_model_path(exc),
            content_type=response.headers.get("Content-Type", ""),
            etag=response.headers.get("ETag", ""),
        ) from exc
"""


def _tolerate_unknown_enum_values(file_path: Path) -> int:
    source = file_path.read_text()
    checks = len(re.findall(r"^def check_\w+\(", source, re.MULTILINE))
    if not checks:
        return 0

    def _rewrite(match: re.Match[str]) -> str:
        type_name = match.group("type")
        return (
            f"{match.group('head')}"
            f'    return cast({type_name}, unknown_enum("{type_name}", value))\n'
        )

    rewritten, substitutions = _ENUM_CHECK_PATTERN.subn(_rewrite, source)
    if substitutions != checks or "raise TypeError(" in rewritten:
        raise ValueError(
            f"Unexpected enum check layout in {file_path}: {checks} check function(s), "
            f"{substitutions} rewritten"
        )
    rewritten = _with_cast_import(rewritten, file_path)
    if rewritten.count(_ENUM_IMPORT_LINE) != 1:
        raise ValueError(f"Unexpected enum import layout in {file_path}")
    rewritten = rewritten.replace(
        _ENUM_IMPORT_LINE, _ENUM_IMPORT_LINE + "\n" + _TOLERANT_ENUM_IMPORT, 1
    )
    file_path.write_text(rewritten)
    return substitutions


def _tolerate_null_values(file_path: Path) -> tuple[int, int]:
    source = file_path.read_text()
    optional_sites = 0
    # F-581: plain strings bypass the generator's _value conversion step.
    # Without the null guard, SAND updates send null for unused timestamps.
    timestamp_keys = (
        SAND_EVENT_FIELD_TOKENIZED_TIMESTAMPS
        if file_path.name == "type_configuration_event_fields.py"
        else ()
    )

    def _optional(match: re.Match[str]) -> str:
        nonlocal optional_sites
        indent, name = match.group("indent"), match.group("name")
        if not name.startswith("_") and match.group("key") not in timestamp_keys:
            return match.group(0)
        # A key typed ``Any`` already carries None through without failing.
        if re.search(r"\bAny\b", match.group("next")):
            return match.group(0)
        optional_sites += 1
        return (
            f"{match.group('pop')}"
            f"{indent}if {name} is None:\n"
            f'{indent}    {name} = null_as_unset(cls.__name__, "{match.group("key")}")\n'
        )

    def _required_list(match: re.Match[str]) -> str:
        indent = match.group("indent")
        return f'{indent}{match.group("name")} = d.pop("{match.group("key")}") or []\n{indent}for '

    rewritten = _OPTIONAL_POP_PATTERN.sub(_optional, source)
    rewritten, list_sites = _REQUIRED_LIST_POP_PATTERN.subn(_required_list, rewritten)
    if optional_sites:
        types_import = _TYPES_IMPORT_PATTERN.search(rewritten)
        if types_import is None:
            raise ValueError(f"Unexpected model import layout in {file_path}")
        start = types_import.start()
        rewritten = rewritten[:start] + _TOLERANT_MODEL_IMPORT + rewritten[start:]
    if rewritten != source:
        file_path.write_text(rewritten)
    return optional_sites, list_sites


def _record_parse_failure_detail(errors_path: Path, *, with_reason: bool) -> None:
    if not errors_path.exists():
        raise ValueError(f"No errors module in {errors_path.parent}")
    source = errors_path.read_text()
    if source.count(_MALFORMED_CLASS_OLD) != 1 or source.count(_MALFORMED_RAISE_OLD) != 1:
        raise ValueError(f"Unexpected MalformedResponse layout in {errors_path}")
    source = source.replace(_MALFORMED_CLASS_OLD, _MALFORMED_CLASS_NEW, 1)
    source = source.replace(
        _MALFORMED_RAISE_OLD,
        _MALFORMED_RAISE_WITH_REASON if with_reason else _MALFORMED_RAISE_WITHOUT_REASON,
        1,
    )
    errors_path.write_text(source)


def tolerate_response_drift(
    generated_output_path: Path, service_key: str, *, enforce_floors: bool = True
) -> None:
    """Stop one value the spec does not know from failing a whole response.

    The generator emits closed ``Literal`` enums whose ``check_*`` raised
    TypeError on any other value, and typed optional keys that crashed on an
    explicit null. One entity type with a new ``nodeShape`` therefore failed
    ``admin.entity_types.list()`` and ``verify_connection()`` with no hint of
    which key was at fault. Four one-value patches had already chased this.

    Args:
        generated_output_path: Root of one service's generated tree.
        service_key: The service the tree belongs to. It decides whether a
            parse failure may quote the text of the underlying exception, and
            which rewrite floors apply.
        enforce_floors: Fail when the tree yields fewer rewrite sites than
            ``_TOLERANCE_FLOORS`` expects. Off only for hand-built test trees.

    Raises:
        ValueError: When a ``check_*`` function, a model import block or the
            P-46 error module no longer has the layout this patch rewrites, or
            the rewrite counts fall below the floor for the service.
    """
    if (generated_output_path / _TOLERANT_MODULE).exists():
        return
    models_path = generated_output_path / "models"
    counts = [0, 0, 0]
    model_files = sorted(models_path.rglob("*.py")) if models_path.exists() else []
    for file_path in model_files:
        if file_path.name == "__init__.py":
            continue
        counts[0] += _tolerate_unknown_enum_values(file_path)
        optional_sites, list_sites = _tolerate_null_values(file_path)
        counts[1] += optional_sites
        counts[2] += list_sites
    floors = _TOLERANCE_FLOORS.get(service_key)
    if enforce_floors:
        if floors is None:
            raise ValueError(
                f"No rewrite floors for service {service_key!r}; add a row to _TOLERANCE_FLOORS"
            )
        if any(count < floor for count, floor in zip(counts, floors, strict=True)):
            raise ValueError(
                f"Rewrote {counts[0]} enum checks, {counts[1]} optional typed keys and "
                f"{counts[2]} required lists in {generated_output_path}, below the floors "
                f"{floors!r}: the generated from_dict layout has changed"
            )
    _record_parse_failure_detail(
        generated_output_path / "errors.py",
        with_reason=service_key not in _REASON_REDACTED_SERVICES,
    )
    (generated_output_path / _TOLERANT_MODULE).write_text(_TOLERANT_SOURCE)


# ---------------------------------------------------------------------------
# Patch registry
# ---------------------------------------------------------------------------
# Ordering matters: several patches rewrite the same file and must run in the
# sequence listed here (this reproduces the historical application order).
# Service scoping matters too: a patch listed for the wrong service fails
# loudly because its target file will not exist in that generated tree.

REGISTRY: tuple[Patch, ...] = (
    Patch(
        id="P-01",
        services=(),
        targets=(),
        reason="generated modules need `from __future__ import annotations` for py3.10+ typing",
        upstream_note="generator limitation; revisit when openapi-python-client emits it natively",
        apply=add_future_annotations_imports,
    ),
    Patch(
        id="P-02",
        services=("datahub",),
        targets=("models/sheet_cell_type.py",),
        reason="service emits sheet cell types in mixed case; spec declares exact-case enum",
        upstream_note="Data Hub responses should emit enum casing exactly as declared",
        apply=partial(
            add_case_insensitive_enum_check,
            relative_path="models/sheet_cell_type.py",
            type_name="SheetCellType",
            values_name="SHEET_CELL_TYPE_VALUES",
            check_name="check_sheet_cell_type",
        ),
    ),
    Patch(
        id="P-03",
        services=("workflows",),
        targets=("models/participant_rep_type.py",),
        reason="service emits participant types in mixed case; spec declares exact-case enum",
        upstream_note="Workflows responses should emit enum casing exactly as declared",
        apply=partial(
            add_case_insensitive_enum_check,
            relative_path="models/participant_rep_type.py",
            type_name="ParticipantRepType",
            values_name="PARTICIPANT_REP_TYPE_VALUES",
            check_name="check_participant_rep_type",
        ),
    ),
    Patch(
        id="P-04",
        services=("datahub",),
        targets=("models/data_field_data_type.py",),
        reason="platform uses enum value USER_GROUP that the spec omits",
        upstream_note="Data Hub spec defect; delete once upstream adds the value",
        apply=partial(
            add_enum_value,
            relative_path="models/data_field_data_type.py",
            enum_value="USER_GROUP",
        ),
    ),
    Patch(
        id="P-05",
        services=("sand",),
        targets=("models/type_category.py",),
        reason="platform uses enum value transactionRelationship that the spec omits",
        upstream_note="SAND spec defect; delete once upstream adds the value",
        apply=partial(
            add_enum_value,
            relative_path="models/type_category.py",
            enum_value="transactionRelationship",
        ),
    ),
    Patch(
        id="P-06",
        services=("workflows",),
        targets=("models/workflow_process_rep_state.py",),
        reason="platform reports process state CANCELLED that the spec omits",
        upstream_note="Workflows spec defect; delete once upstream adds the value",
        apply=partial(
            add_enum_value,
            relative_path="models/workflow_process_rep_state.py",
            enum_value="CANCELLED",
        ),
    ),
    Patch(
        id="P-07",
        services=("alerts",),
        targets=(ALERTS_SCENARIO_VALUE_PATCH_PATH,),
        reason="spec models ExtendedScenarioFiredEventRep.value as an object but the service "
        "also returns scalars",
        upstream_note="Alerts spec should declare value as oneOf/any; delete when fixed",
        apply=patch_extended_scenario_fired_event_value,
    ),
    Patch(
        id="P-08",
        services=("alerts",),
        targets=("models/disposition_request.py",),
        reason="generated serializer assumes typed disposition items; runtime also passes "
        "plain mappings and scalars",
        upstream_note="Alerts spec should model the disposition item union; delete when fixed",
        apply=patch_disposition_request_serialization,
    ),
    Patch(
        id="P-09",
        services=("alerts",),
        targets=("api/alerting_events/create_alerting_events_from_flat_and_nested.py",),
        reason="service requires the vendor flat+json request content type, not application/json",
        upstream_note="Alerts spec should declare the vendor type as the request media type",
        apply=partial(
            prefer_generated_request_content_type,
            relative_path="api/alerting_events/create_alerting_events_from_flat_and_nested.py",
            content_type="application/vnd.sas.investigation.triage.alerting.data.flat+json",
        ),
    ),
    Patch(
        id="P-10",
        services=("alerts",),
        targets=("api/alert_dispositions/create_perform_dispositions.py",),
        reason="service requires the vendor disposition.request+json content type",
        upstream_note="Alerts spec should declare the vendor type as the request media type",
        apply=partial(
            prefer_generated_request_content_type,
            relative_path="api/alert_dispositions/create_perform_dispositions.py",
            content_type="application/vnd.sas.investigation.triage.disposition.request+json",
        ),
    ),
    Patch(
        id="P-11",
        services=("alerts",),
        targets=("api/alerts/create_perform_action.py",),
        reason="service requires the vendor action.request+json content type",
        upstream_note="Alerts spec should declare the vendor type as the request media type",
        apply=partial(
            prefer_generated_request_content_type,
            relative_path="api/alerts/create_perform_action.py",
            content_type="application/vnd.sas.investigation.triage.action.request+json",
        ),
    ),
    Patch(
        id="P-12",
        services=("alerts",),
        targets=("api/alerts/create_perform_simple_disposition_on_alert.py",),
        reason="service requires the vendor action.request+json content type",
        upstream_note="Alerts spec should declare the vendor type as the request media type",
        apply=partial(
            prefer_generated_request_content_type,
            relative_path="api/alerts/create_perform_simple_disposition_on_alert.py",
            content_type="application/vnd.sas.investigation.triage.action.request+json",
        ),
    ),
    Patch(
        id="P-13",
        services=("alerts",),
        targets=(
            "api/scenario_fired_event_dispositions/create_scenario_fired_event_dispositions.py",
        ),
        reason="service requires the vnd.sas.collection+json request content type",
        upstream_note="Alerts spec should declare the vendor type as the request media type",
        apply=partial(
            prefer_generated_request_content_type,
            relative_path=(
                "api/scenario_fired_event_dispositions/create_scenario_fired_event_dispositions.py"
            ),
            content_type="application/vnd.sas.collection+json",
        ),
    ),
    Patch(
        id="P-14",
        services=("alerts",),
        targets=("api/alerting_events/create_alerting_events_from_flat_and_nested.py",),
        reason="generated parser rejects the actual creation response shape",
        upstream_note="Alerts spec response schema mismatch; delete when fixed",
        apply=patch_alerting_events_create_response,
    ),
    Patch(
        id="P-15",
        services=("alerts",),
        targets=("api/alerts/create_perform_action.py",),
        reason="service returns 403 for permission errors but the spec omits it, so the "
        "generated parser would discard the error body",
        upstream_note="Alerts spec should document the 403 response",
        apply=partial(
            add_error_status_case,
            relative_path="api/alerts/create_perform_action.py",
            status_code=403,
        ),
    ),
    Patch(
        id="P-16",
        services=("alerts",),
        targets=(
            "api/scenario_fired_event_dispositions/create_scenario_fired_event_dispositions.py",
        ),
        reason="service returns 403 for permission errors but the spec omits it",
        upstream_note="Alerts spec should document the 403 response",
        apply=partial(
            add_error_status_case,
            relative_path=(
                "api/scenario_fired_event_dispositions/create_scenario_fired_event_dispositions.py"
            ),
            status_code=403,
        ),
    ),
    Patch(
        id="P-17",
        services=("datahub",),
        targets=("api/documents/create_document_lock.py",),
        reason="service returns 201 with an empty body; generated parser would crash "
        "JSON-decoding it",
        upstream_note="Data Hub spec should declare the empty 201 response",
        apply=partial(
            allow_empty_json_response,
            relative_path="api/documents/create_document_lock.py",
            status_code=201,
        ),
    ),
    Patch(
        id="P-18",
        services=("datahub",),
        targets=("api/documents/patch_document.py",),
        reason="generator emits `isinstance(body, list[T])` which is invalid at runtime",
        upstream_note="openapi-python-client defect; delete when the generator is fixed",
        apply=partial(
            patch_list_isinstance_checks,
            relative_path="api/documents/patch_document.py",
        ),
    ),
    Patch(
        id="P-19",
        services=("datahub",),
        targets=("api/documents/patch_document.py",),
        reason="spec declares application/json-patch; the service requires "
        "application/json-patch+json",
        upstream_note="Data Hub spec media-type typo; delete when fixed",
        apply=partial(
            replace_content_type_literal,
            relative_path="api/documents/patch_document.py",
            old='headers["Content-Type"] = "application/json-patch"\n',
            new='headers["Content-Type"] = "application/json-patch+json"\n',
        ),
    ),
    Patch(
        id="P-20",
        services=("workflows",),
        targets=("api/workflows/start_workflow_process_by_name.py",),
        reason="generator emits `isinstance(body, list[T])` which is invalid at runtime",
        upstream_note="openapi-python-client defect; delete when the generator is fixed",
        apply=partial(
            patch_list_isinstance_checks,
            relative_path="api/workflows/start_workflow_process_by_name.py",
        ),
    ),
    *(
        Patch(
            id=patch_id,
            services=("workflows",),
            targets=(relative_path,),
            reason=f"spec omits {'/'.join(str(code) for code in status_codes)} error "
            "responses; add typed error parsing so failures surface instead of None",
            upstream_note="Workflows spec should document its error responses",
            apply=partial(
                add_error_response_helper,
                relative_path=relative_path,
                status_codes=status_codes,
            ),
        )
        for patch_id, relative_path, status_codes in (
            ("P-21", "api/processes/delete_workflow_process.py", (404, 500)),
            ("P-22", "api/tasks/claim_workflow_tasks_selected.py", (400, 500)),
            ("P-23", "api/tasks/update_claim_workflow_task.py", (400, 404, 500)),
            ("P-24", "api/tasks/update_claim_released_workflow_task.py", (400, 404, 500)),
            (
                "P-25",
                "api/tasks/update_claim_released_by_administrator_workflow_task.py",
                (400, 404, 500),
            ),
            ("P-26", "api/tasks/update_complete_workflow_task.py", (400, 404, 500)),
            ("P-27", "api/workflows/start_workflow_process_by_name.py", (400, 404, 500)),
        )
    ),
    Patch(
        id="P-28",
        services=("sand",),
        targets=(SAND_SEARCH_RESPONSE_PATCH_PATH,),
        reason="SearchResponse.visualizations arrives as a mapping on some tenants; the "
        "generated model only accepts a list",
        upstream_note="SAND spec should declare the polymorphic shape with oneOf",
        apply=patch_sand_search_response_visualizations,
    ),
    *(
        Patch(
            id=patch_id,
            services=("sand",),
            targets=(relative_path,),
            reason=f"SAND requires Accept: {accept_header} for the correct response shape",
            upstream_note="SAND spec should describe vendor response media types so the "
            "generator infers the Accept header",
            apply=partial(
                add_default_accept_header,
                relative_path=relative_path,
                accept_header=accept_header,
            ),
        )
        for patch_id, relative_path, accept_header in (
            ("P-29", "api/search/search.py", "application/vnd.sas.sand.search.response+json"),
            ("P-30", "api/network/graph_search.py", "application/vnd.sas.sand.graph+json"),
            ("P-31", "api/network/graph_traversal.py", "application/vnd.sas.sand.graph+json"),
            ("P-32", "api/network/paths_search.py", "application/vnd.sas.collection+json"),
            (
                "P-33",
                "api/network/related_objects_search.py",
                "application/vnd.sas.collection+json",
            ),
            ("P-34", "api/search/highlight.py", "application/vnd.sas.sand.highlighting+json"),
        )
    ),
    Patch(
        id="P-35",
        services=("datahub",),
        targets=("api/documents/bulk_upload_internal_documents.py",),
        reason="POST /documents/bulk returns 200 but the spec documents only 201, so every "
        "successful bulk upsert raised UnexpectedStatus",
        upstream_note="Data Hub spec defect; delete once upstream documents the 200 response "
        "(sibling POST /links/bulk already documents 200)",
        apply=partial(
            add_success_status_case,
            relative_path="api/documents/bulk_upload_internal_documents.py",
            status_code=200,
            documented_status_code=201,
            model_name="BulkOperationResultCollection",
        ),
    ),
    Patch(
        id="P-36",
        services=("workflows",),
        targets=("models/variable_rep_type.py",),
        reason=(
            "VI 11.1 emits process-variable type DURATION that the spec omits; "
            "listing definitions raised TypeError (live-verified 2026-09-12)"
        ),
        upstream_note="Workflows spec defect; delete once upstream adds the value",
        apply=partial(
            add_enum_value,
            relative_path="models/variable_rep_type.py",
            enum_value="DURATION",
        ),
    ),
    *(
        Patch(
            id=patch_id,
            services=("workflows",),
            targets=(relative_path,),
            reason=f"spec omits {'/'.join(str(code) for code in status_codes)} error "
            "responses and the tenant answers 404 with a non-JSON body when no vendor "
            "Accept is sent (live-verified 2026-09-12); add tolerant error parsing",
            upstream_note="Workflows spec should document its error responses",
            apply=partial(
                add_error_response_helper,
                relative_path=relative_path,
                status_codes=status_codes,
            ),
        )
        for patch_id, relative_path, status_codes in (
            ("P-37", "api/workflows/get_workflow.py", (404, 500)),
            ("P-38", "api/workflows/get_workflow_revision.py", (404, 500)),
            ("P-39", "api/workflows/delete_workflow.py", (404, 500)),
        )
    ),
    Patch(
        id="P-41",
        services=("alerts",),
        targets=("models/scenario_fired_event_rep.py",),
        reason="spec models ScenarioFiredEventRep.value as an object but scorecards return "
        "scalars (live-verified 2026-09-12); same defect as P-07 on the extended rep",
        upstream_note="Alerts spec should declare value as oneOf/any; delete when fixed",
        apply=partial(
            patch_extended_scenario_fired_event_value,
            relative_path="models/scenario_fired_event_rep.py",
            value_model="ScenarioFiredEventRepValue",
        ),
    ),
    Patch(
        id="P-42",
        services=("alerts",),
        targets=("models/scenario_fired_event_flat_rep.py",),
        reason="spec models ScenarioFiredEventFlatRep.value as an object but "
        "GET /scenarioFiredEvents/{id} returns scalars (live-verified 2026-09-12)",
        upstream_note="Alerts spec should declare value as oneOf/any; delete when fixed",
        apply=partial(
            patch_extended_scenario_fired_event_value,
            relative_path="models/scenario_fired_event_flat_rep.py",
            value_model="ScenarioFiredEventRepValue",
        ),
    ),
    *(
        Patch(
            id=patch_id,
            services=("datahub",),
            targets=("api/documents/get_filtered_document_collection.py",),
            reason="the spec's requestBody names the filter/id request media types without "
            "+json, which the service rejects as invalid (live-verified 2026-09-13); its own "
            "description tables document the +json forms",
            upstream_note="Data Hub spec should declare the +json request media types",
            apply=partial(
                replace_content_type_literal,
                relative_path="api/documents/get_filtered_document_collection.py",
                old=f'"{media_type}"',
                new=f'"{media_type}+json"',
            ),
        )
        for patch_id, media_type in (
            ("P-44", "application/vnd.sas.investigation.data.document.filter.request"),
            ("P-45", "application/vnd.sas.investigation.data.document.id.request"),
        )
    ),
    Patch(
        id="P-46",
        services=(),
        targets=(),
        reason="generated parsers crash on non-standard statuses and unreadable error bodies, "
        "so failures escaped as ValueError/KeyError instead of a typed SDK error",
        upstream_note="openapi-python-client assumes every documented error body matches its "
        "model and that every status is in HTTPStatus; delete when the generator tolerates both",
        apply=guard_generated_parsing,
    ),
    Patch(
        id="P-47",
        services=(),
        targets=(),
        reason="one enum value or explicit null the spec does not know failed the whole "
        "response, so a tenant one release ahead of the spec broke entire listings",
        upstream_note="openapi-python-client closes every enum and rejects null on a "
        "non-nullable key; delete when the generator can parse leniently. Runs after P-02, "
        "P-03 and P-46 because it rewrites their output",
        apply=tolerate_response_drift,
        needs_service=True,
    ),
    # The same defect in the by-id start made `workflows.start(definition_id=...)`
    # raise TypeError before sending. Only the by-name variant had been patched.
    Patch(
        id="P-48",
        services=("workflows",),
        targets=("api/workflows/start_workflow_process.py",),
        reason="generator emits `isinstance(body, list[T])` which is invalid at runtime",
        upstream_note="openapi-python-client defect; delete when the generator is fixed",
        apply=partial(
            patch_list_isinstance_checks,
            relative_path="api/workflows/start_workflow_process.py",
        ),
    ),
    Patch(
        id="P-49",
        services=("datahub",),
        targets=("api/relationship_links/patch_relationship_link.py",),
        reason="generator emits `isinstance(body, list[T])` which is invalid at runtime",
        upstream_note="openapi-python-client defect; delete when the generator is fixed",
        apply=partial(
            patch_list_isinstance_checks,
            relative_path="api/relationship_links/patch_relationship_link.py",
        ),
    ),
    Patch(
        id="P-50",
        services=("datahub",),
        targets=("api/relationship_links/patch_relationship_link.py",),
        reason="spec declares application/json-patch; the service requires "
        "application/json-patch+json",
        upstream_note="Data Hub spec media-type typo; delete when fixed",
        apply=partial(
            replace_content_type_literal,
            relative_path="api/relationship_links/patch_relationship_link.py",
            old='headers["Content-Type"] = "application/json-patch"\n',
            new='headers["Content-Type"] = "application/json-patch+json"\n',
        ),
    ),
    # `POST /queues` declares three request media types for one
    # `queueRep` schema, so the generated builder had three identical
    # `isinstance` branches and the last one, `application/vnd.sas.collection+json`,
    # labelled a single queue as a collection. `application/json` is the type
    # the sibling PUT sends and the tier-3 live run proved on this plane.
    Patch(
        id="P-51",
        services=("alerts",),
        targets=("api/queues/create_queue.py",),
        reason="spec lists the collection media type for a single queueRep body, and the "
        "generator's last branch won, so a queue was posted as a collection",
        upstream_note="Alerts spec should type the collection variant as queueCollectionRep "
        "or drop it; delete when fixed",
        apply=partial(
            prefer_generated_request_content_type,
            relative_path="api/queues/create_queue.py",
            content_type="application/json",
        ),
    ),
    # Two report queries carry a vendor media type whose subtype ends in
    # `/json` instead of `+json`; it is syntactically invalid and was the branch
    # that won over the valid `application/json` one.
    Patch(
        id="P-52",
        services=("alerts",),
        targets=("api/reports/create_disposition_history_users_report_query.py",),
        reason="spec media type '.../user.date.query/json' is malformed and beat "
        "application/json as the last generated branch",
        upstream_note="Alerts spec media-type typo; delete when fixed",
        apply=partial(
            prefer_generated_request_content_type,
            relative_path="api/reports/create_disposition_history_users_report_query.py",
            content_type="application/json",
        ),
    ),
    Patch(
        id="P-53",
        services=("alerts",),
        targets=("api/reports/create_user_disposition_hierarchy_query.py",),
        reason="spec media type '.../user.date.query/json' is malformed and beat "
        "application/json as the last generated branch",
        upstream_note="Alerts spec media-type typo; delete when fixed",
        apply=partial(
            prefer_generated_request_content_type,
            relative_path="api/reports/create_user_disposition_hierarchy_query.py",
            content_type="application/json",
        ),
    ),
    # `POST /alertDispositions` answers 201 with the created disposition,
    # but the spec documents only 200. The generated parser raised on the 201,
    # so a disposition the server had created was reported as a failure and a
    # caller's retry then hit a conflict on the id it had just written.
    Patch(
        id="P-54",
        services=("alerts",),
        targets=("api/alert_dispositions/create_disposition.py",),
        reason="POST /alertDispositions returns 201 but the spec documents only 200, so "
        "every successful create raised MalformedResponseError (live-verified 2026-10-20)",
        upstream_note="Alerts spec defect; delete once upstream documents the 201 response",
        apply=partial(
            add_success_status_case,
            relative_path="api/alert_dispositions/create_disposition.py",
            status_code=201,
            documented_status_code=200,
            model_name="AlertDispositionRep",
        ),
    ),
    *(
        Patch(
            id=patch_id,
            services=("sand",),
            targets=(relative_path,),
            reason="The SAND index and synonym writes are sent with Accept: application/json; "
            "without it the binding sends */* and the handwritten layer would have to "
            "bypass the generated operation to keep the header",
            upstream_note="SAND spec should describe the response media types so the "
            "generator infers the Accept header",
            apply=partial(
                add_default_accept_header,
                relative_path=relative_path,
                accept_header="application/json",
            ),
        )
        for patch_id, relative_path in (
            ("P-55", "api/index/create_indices.py"),
            ("P-56", "api/index/create_index.py"),
            ("P-57", "api/administration/admin_operation.py"),
            ("P-58", "api/configuration/create_synonyms.py"),
            ("P-59", "api/configuration/delete_synonyms.py"),
        )
    ),
    *(
        Patch(
            id=patch_id,
            services=("transport",),
            targets=(relative_path,),
            reason=f"The solution {action} is sent with Accept: {accept_header}; without it "
            "the binding sends */* and the handwritten layer would have to bypass the "
            "generated operation to keep the header",
            upstream_note="Transport spec should list the response media types so the "
            "generator infers the Accept header",
            apply=partial(
                add_default_accept_header,
                relative_path=relative_path,
                accept_header=accept_header,
            ),
        )
        for patch_id, relative_path, accept_header, action in (
            ("P-60", "api/export/export_all.py", "application/zip", "export"),
            ("P-61", "api/import_/import_all_from_zip.py", "application/json", "import"),
        )
    ),
    Patch(
        id="P-62",
        services=("files",),
        targets=("api/files/create_new_file.py",),
        reason="createNewFile sets Content-Type from its header parameter and then overwrites "
        "it with the body's declared */*, so every uploaded file would be stored as */* "
        "",
        upstream_note="Files spec should not declare Content-Type both as a header parameter "
        "and through a */* request body",
        apply=partial(keep_declared_content_type, relative_path="api/files/create_new_file.py"),
    ),
    Patch(
        id="P-63",
        services=("files",),
        targets=("api/files/create_new_file.py",),
        reason="The spec lists the raw upload as /files#rawUpload to tell it from the multipart "
        "upload on the same path; the fragment is never sent, but it would show on every "
        "request URL the SDK logs or reports",
        upstream_note="Not a defect as such: OpenAPI has no other way to list two request "
        "shapes under one path and method",
        apply=partial(
            strip_path_fragment,
            relative_path="api/files/create_new_file.py",
            path="/files#rawUpload",
        ),
    ),
    Patch(
        id="P-64",
        services=("datahub",),
        targets=("api/relationship_links/bulk_upsert_links.py",),
        reason="POST /links/bulk declares application/vnd.sas.collection and the server answers "
        "415 to it; it accepts application/vnd.sas.collection+json",
        upstream_note="Data Hub spec should declare the +json media type, as POST /documents/bulk "
        "does",
        apply=partial(
            replace_content_type_literal,
            relative_path="api/relationship_links/bulk_upsert_links.py",
            old='headers["Content-Type"] = "application/vnd.sas.collection"\n',
            new='headers["Content-Type"] = "application/vnd.sas.collection+json"\n',
        ),
    ),
    *(
        Patch(
            id=patch_id,
            services=(service,),
            targets=(relative_path,),
            reason="The handwritten call sent Accept: application/json; the binding sends */*, so "
            "the generated operation would not send the same request",
            upstream_note="The spec should list the response media types so the generator "
            "infers the Accept header",
            apply=partial(
                add_default_accept_header,
                relative_path=relative_path,
                accept_header="application/json",
            ),
        )
        for patch_id, service, relative_path in (
            ("P-65", "datahub", "api/relationship_links/bulk_upsert_links.py"),
            ("P-66", "alerts", "api/suppressed_scenarios/create_suppressed_scenarios.py"),
            ("P-67", "datahub", "api/async_jobs/create_async_job.py"),
            ("P-68", "datahub", "api/documents/patch_document.py"),
        )
    ),
    Patch(
        id="P-69",
        services=("sand",),
        targets=("api/network/paths_search.py",),
        reason="SAND reads the request version from the media type, and without one it reads an "
        "older form that has no types and query and answers 400 95330 to them",
        upstream_note="SAND spec should declare the media type with ;version=3",
        apply=partial(
            replace_content_type_literal,
            relative_path="api/network/paths_search.py",
            old='"application/vnd.sas.sand.paths.request+json"',
            new='"application/vnd.sas.sand.paths.request+json;version=3"',
        ),
    ),
)


def _failure_message(patch: Patch, service_key: str, cause: str) -> str:
    return (
        f"Patch {patch.id} ({service_key}) failed: {cause}\n"
        f"  Why this patch exists: {patch.reason}.\n"
        f"  Upstream: {patch.upstream_note}.\n"
        "  Likely cause: the new spec version moved, renamed, or fixed this operation/model.\n"
        "  How to fix:\n"
        "    - if upstream fixed the issue, delete this patch from "
        "tools/generate_sdk/_patches.py REGISTRY\n"
        "    - if the file moved or was renamed, update the patch's targets\n"
        "    - see website/docs/Contributing/Api-Version-Updates.md#patch-failures"
    )


def _patch_footprint(generated_output_path: Path, patch: Patch) -> dict[str, str]:
    """Digest the files a patch is allowed to touch (the whole tree when it names none)."""
    if not patch.targets:
        return tree_digest(generated_output_path)
    return {
        target: hashlib.sha256((generated_output_path / target).read_bytes()).hexdigest()
        for target in patch.targets
    }


def run_patches(
    generated_output_path: Path, service: ServiceSpec, *, allow_noop: bool = False
) -> list[Patch]:
    """Apply every registered patch for ``service`` to the generated tree.

    There are no silent skips. A missing target file or an unexpected
    generated-code layout raises :class:`PatchError` with triage guidance —
    previously some patches silently no-opped when a spec version bump moved
    their target, dropping the fix without anyone noticing.

    A patch that changes nothing is a failure too. The pipeline always
    patches freshly generated output, so the helpers' "already applied" early
    returns only ever fire when upstream has shipped the fix. Such a patch kept
    printing "applied", the registry only grew, and ``--list-patches`` stopped
    being a list of open upstream defects.

    Args:
        generated_output_path: Root of one service's freshly generated tree.
        service: The service the tree belongs to.
        allow_noop: Accept a patch that changes nothing. Only for re-running the
            registry over an already patched tree, as the idempotency tests do.

    Returns:
        The patches that were applied, in order.

    Raises:
        PatchError: When a target is missing, a patch does not recognise the
            generated layout, or a patch changed nothing.
    """

    applied: list[Patch] = []
    for patch in REGISTRY:
        if patch.services and service.key not in patch.services:
            continue
        for target in patch.targets:
            if not (generated_output_path / target).exists():
                raise PatchError(
                    _failure_message(
                        patch,
                        service.key,
                        f"target file {target} does not exist in the generated output",
                    )
                )
        before = _patch_footprint(generated_output_path, patch)
        try:
            if patch.needs_service:
                patch.apply(generated_output_path, service.key)
            else:
                patch.apply(generated_output_path)
        except ValueError as exc:
            raise PatchError(_failure_message(patch, service.key, str(exc))) from exc
        if not allow_noop and _patch_footprint(generated_output_path, patch) == before:
            raise PatchError(
                _failure_message(
                    patch,
                    service.key,
                    "the patch changed nothing, so the freshly generated code already "
                    "has this fix: upstream appears to have corrected the spec or the "
                    "generator. Delete the patch from REGISTRY",
                )
            )
        applied.append(patch)
    print(
        f"{service.key}: applied {len(applied)} patches "
        f"({', '.join(patch.id for patch in applied)})"
    )
    return applied


def render_patch_table() -> str:
    """Render the patch registry as a markdown table (``--list-patches``)."""

    lines = [
        "| ID | Services | Targets | Reason | Upstream note |",
        "| --- | --- | --- | --- | --- |",
    ]
    for patch in REGISTRY:
        services = ", ".join(patch.services) or "all"
        targets = ", ".join(f"`{target}`" for target in patch.targets) or "whole tree"
        lines.append(
            f"| {patch.id} | {services} | {targets} | {patch.reason} | {patch.upstream_note} |"
        )
    return "\n".join(lines) + "\n"
