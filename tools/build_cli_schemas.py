# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Write, or check, the JSON Schema files of the CLI's ``--json`` output.

Each command's document (``{"schema": ..., "data": ...}``) and the error
document are described by the pydantic models in ``sasvi.cli.schemas.models``.
This tool renders them into ``src/sasvi/cli/schemas/json/*.schema.json``,
which ship in the wheel.

Run ``python -m tools.build_cli_schemas`` after changing a model or a version,
and commit the files. ``--check`` (run by ``tools.verify``) fails when a file
is missing, stale, or left over from a schema that no longer exists.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sasvi.cli.schemas import SCHEMA_DIR, schema_file_name
from sasvi.cli.schemas.models import json_schema, registered_commands


def render() -> dict[str, str]:
    """Render every schema file.

    Returns:
        File name to file content.
    """
    return {
        schema_file_name(command): json.dumps(json_schema(command), indent=2, sort_keys=True) + "\n"
        for command in registered_commands()
    }


def _existing(directory: Path) -> dict[str, str]:
    if not directory.is_dir():
        return {}
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(directory.glob("*.schema.json"))
    }


def check(directory: Path = SCHEMA_DIR) -> list[str]:
    """Compare the files on disk with a fresh render.

    Args:
        directory: The schema directory.

    Returns:
        One line per missing, stale or left-over file; empty when all match.
    """
    wanted = render()
    present = _existing(directory)
    problems = [f"missing: {name}" for name in sorted(set(wanted) - set(present))]
    problems += [f"left over: {name}" for name in sorted(set(present) - set(wanted))]
    problems += [
        f"stale: {name}"
        for name in sorted(set(wanted) & set(present))
        if wanted[name] != present[name]
    ]
    return problems


def write(directory: Path = SCHEMA_DIR) -> int:
    """Write every schema file and remove the left-over ones.

    Args:
        directory: The schema directory.

    Returns:
        The number of files written.
    """
    directory.mkdir(parents=True, exist_ok=True)
    wanted = render()
    for name in set(_existing(directory)) - set(wanted):
        (directory / name).unlink()
    for name, content in wanted.items():
        (directory / name).write_text(content, encoding="utf-8")
    return len(wanted)


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments, or ``None`` for ``sys.argv``.

    Returns:
        The process exit code.
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="fail when a file is stale")
    arguments = parser.parse_args(argv)
    if arguments.check:
        problems = check()
        if problems:
            print("CLI JSON schemas are stale; run `python -m tools.build_cli_schemas`:")
            for line in problems:
                print(f"  {line}")
            return 1
        print(f"CLI JSON schemas are current ({len(render())} files).")
        return 0
    count = write()
    print(f"wrote {count} schema files to {SCHEMA_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
