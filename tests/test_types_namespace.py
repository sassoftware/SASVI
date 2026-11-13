# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``sasvi.types.<service>`` holds a service's generated wire types and models.

Both come from the generator, and a spec refresh can add a model whose name a
wire type already has. The wire type is bound first, so the model would be
unreachable under that name without anything failing. The rename table in
``sasvi.types._forward`` names every such clash, and these tests fail when the
clashes and the table disagree.
"""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

from sasvi.types._forward import _RENAMED_MODELS

_TYPES_DIR = Path(__file__).resolve().parent.parent / "src" / "sasvi" / "types"
# The service modules that forward models: each one calls `_forward`.
_MODEL_SERVICES = sorted(
    path.stem
    for path in _TYPES_DIR.glob("*.py")
    if not path.stem.startswith("_") and "_forward(" in path.read_text(encoding="utf-8")
)


def _generated(service: str) -> tuple[list[str], list[str]]:
    models = importlib.import_module(f"sasvi._generated.{service}.models")
    wire = importlib.import_module(f"sasvi._generated.{service}.types")
    return list(models.__all__), list(wire.__all__)


def test_the_four_model_services_forward_their_models() -> None:
    assert _MODEL_SERVICES == ["alerts", "datahub", "sand", "workflows"]
    assert set(_RENAMED_MODELS) <= set(_MODEL_SERVICES)


@pytest.mark.parametrize("service", _MODEL_SERVICES)
def test_every_model_name_a_wire_type_already_has_is_renamed(service: str) -> None:
    model_names, wire_names = _generated(service)
    renamed = _RENAMED_MODELS.get(service, {})

    assert set(model_names) & set(wire_names) == set(renamed), (
        f"sasvi.types.{service}: a generated model and a generated wire type share a "
        "name. Add the model to _RENAMED_MODELS in src/sasvi/types/_forward.py."
    )
    # A new name must not collide either.
    assert not set(renamed.values()) & {*model_names, *wire_names}


@pytest.mark.parametrize("service", _MODEL_SERVICES)
def test_the_public_names_are_the_wire_types_then_every_model(service: str) -> None:
    public = importlib.import_module(f"sasvi.types.{service}")
    models = importlib.import_module(f"sasvi._generated.{service}.models")
    wire = importlib.import_module(f"sasvi._generated.{service}.types")
    model_names, wire_names = _generated(service)
    renamed = _RENAMED_MODELS.get(service, {})

    assert public.__all__ == [*wire_names, *(renamed.get(name, name) for name in model_names)]
    assert len(set(public.__all__)) == len(public.__all__)
    for name in wire_names:
        assert getattr(public, name) is getattr(wire, name)
    for name in model_names:
        assert getattr(public, renamed.get(name, name)) is getattr(models, name)


def test_datahub_file_is_the_upload_payload_and_file_model_the_metadata() -> None:
    from sasvi._generated.datahub.models.file import File as Metadata
    from sasvi._generated.datahub.types import File as Upload
    from sasvi.types.datahub import File, FileModel

    assert File is Upload
    assert FileModel is Metadata
