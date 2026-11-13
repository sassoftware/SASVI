# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Guards for the custom generator template.

``tools/generate_sdk/templates/endpoint_module.py.jinja`` replaces the
generator's own endpoint template so that operations with a binary response get
``stream()`` and ``stream_async()``. The template has no blocks to extend, so it
is a full copy. These tests keep the copy honest across generator upgrades and
pin which generated modules carry the stream functions.
"""

from __future__ import annotations

import re
from pathlib import Path

import httpx2
import openapi_python_client

from tools.generate_sdk._generator import TEMPLATE_DIR

_ROOT = Path(__file__).resolve().parents[1]
_GENERATED = _ROOT / "src" / "sasvi" / "_generated"
_PACKAGE_TEMPLATES = Path(openapi_python_client.__file__).resolve().parent / "templates"
_OUR_BLOCK = re.compile(r"\{# sasvi-stream:start #\}.*?\{# sasvi-stream:end #\}\n", re.DOTALL)

#: Every generated operation with a binary 2xx response, as ``<service>/api/...``.
_STREAMING_MODULES = {
    "alerts/api/config/get_config.py",
    "datahub/api/files/get_detached_file.py",
    "datahub/api/files/get_file_associated_with_child_object.py",
    "datahub/api/files/get_file_associated_with_object.py",
    "datahub/api/icons/get_icon_bytes.py",
    "datahub/api/icons/get_icon_bytes_by_name.py",
    "transport/api/export/export_all.py",
}


def test_only_the_endpoint_template_is_replaced() -> None:
    """A second replaced template would need its own drift check."""
    assert sorted(path.name for path in TEMPLATE_DIR.iterdir()) == ["endpoint_module.py.jinja"]


def test_the_endpoint_template_is_the_packages_own_plus_the_stream_blocks() -> None:
    """Fails when a generator upgrade changes the upstream template.

    Re-sync the copy: take the new upstream file and put the two
    ``sasvi-stream`` blocks back in the same places.
    """
    ours = (TEMPLATE_DIR / "endpoint_module.py.jinja").read_text(encoding="utf-8")
    upstream = (_PACKAGE_TEMPLATES / "endpoint_module.py.jinja").read_text(encoding="utf-8")
    assert len(_OUR_BLOCK.findall(ours)) == 2
    assert _OUR_BLOCK.sub("", ours) == upstream


def test_stream_functions_exist_exactly_where_the_response_is_binary() -> None:
    carrying = {
        path.relative_to(_GENERATED).as_posix()
        for path in _GENERATED.rglob("*.py")
        if "\ndef stream(" in path.read_text(encoding="utf-8")
    }
    assert carrying == _STREAMING_MODULES
    for relative in _STREAMING_MODULES:
        source = (_GENERATED / relative).read_text(encoding="utf-8")
        assert "\nasync def stream_async(" in source, relative


def test_no_generated_multipart_request_fixes_its_boundary() -> None:
    """A fixed ``boundary=+++`` cut short any upload whose content held ``\\r\\n--+++``.

    Generator 0.29 set it on every multipart/form-data body. The template now
    leaves the header to httpx2, which picks a random boundary per request.
    """
    fixed = [
        path.relative_to(_GENERATED).as_posix()
        for path in _GENERATED.rglob("*.py")
        if "boundary=+++" in path.read_text(encoding="utf-8")
    ]
    assert fixed == []


def test_a_generated_multipart_body_gets_a_random_boundary() -> None:
    from sasvi._generated.files.api.files import create_new_file_multi_part as op
    from sasvi._generated.files.models.create_new_file_multi_part_body import (
        CreateNewFileMultiPartBody,
    )
    from sasvi._generated.files.types import File

    body = CreateNewFileMultiPartBody(file=File(payload=b"a\r\n--+++\r\nb", file_name="x.bin"))
    kwargs = op._get_kwargs(body=body)
    assert "Content-Type" not in kwargs.get("headers", {})
    kwargs["url"] = "https://example.test" + kwargs["url"]
    request = httpx2.Client().build_request(**kwargs)
    boundary = request.headers["Content-Type"].split("boundary=", 1)[1]
    assert boundary != "+++"
    assert b"a\r\n--+++\r\nb" in request.read()
