# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Generated models and operation modules load on first use.

``import sasvi`` loaded about 1,400 ``sasvi.*`` modules (0.7 s warm, 4.5 s cold):
each facade imported every operation module at the top, and each generated
``models/__init__.py`` imported every model. The facade aliases were also
numbered in sorted order (``_op0``, ``_op1``), so adding one operation
renumbered thousands of lines.

The import-state cases run in subprocesses, because this process has long since
imported everything. They count modules, not seconds.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from sasvi.api._namespace import _LazyOp
from tools.generate_sdk import _facade
from tools.generate_sdk._lazy import parse_models_init, render_lazy_models_init

_ROOT = Path(__file__).resolve().parent.parent
_API = _ROOT / "src" / "sasvi" / "api"
_FACADES = sorted(
    path for path in _API.glob("*.py") if path.name not in {"__init__.py", "_namespace.py"}
)
_MODEL_SERVICES = ["alerts", "datahub", "sand", "workflows"]


def _probe(code: str) -> dict:
    """Run ``code`` in a fresh interpreter and return the JSON it prints last."""
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, cwd=_ROOT, timeout=120
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


_COUNT = """
import json, sys
def loaded(prefix, part=""):
    return sorted(m for m in sys.modules if m.startswith(prefix) and part in m)
"""

# `sasvi/__init__` imports the handwritten layer, which names models of its own.
# A bare package object in its place lets a probe measure one module's imports.
_BARE_PACKAGE = f"""
import sys, types
package = types.ModuleType("sasvi")
package.__path__ = [{str(_ROOT / "src" / "sasvi")!r}]
sys.modules["sasvi"] = package
"""


# The generator


def test_the_models_init_rewrite_keeps_every_name_and_its_submodule() -> None:
    source = (
        '"""doc"""\n\n'
        "from .queue_rep import QueueRep\n"
        "from .error_2 import (\n    Error2,\n)\n\n"
        '__all__ = (\n    "Error2",\n    "QueueRep",\n)\n'
    )

    mapping = parse_models_init(source)
    rendered = render_lazy_models_init(mapping)

    assert mapping == {"Error2": "error_2", "QueueRep": "queue_rep"}
    assert '"QueueRep": "queue_rep",' in rendered
    assert "    from .queue_rep import QueueRep\n" in rendered
    assert "def __getattr__(name: str)" in rendered
    assert "def __dir__()" in rendered
    compile(rendered, "models/__init__.py", "exec")


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("from .a import X as Y\n", "aliased or star"),
        ("from .a import *\n", "aliased or star"),
        ("from ..a import X\n", "not `from .x`"),
        ("import os\n", "plain import"),
        ("from .a import X\nfrom .b import X\n", "exported by both"),
        ('from .a import X\n__all__ = ("X", "Y")\n', "__all__ does not match"),
    ],
)
def test_the_models_init_rewrite_refuses_what_it_cannot_defer(source: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_models_init(source)


def test_the_rewrite_refuses_to_run_twice() -> None:
    # A second pass would find no top-level relative import and write an empty package.
    rendered = render_lazy_models_init({"QueueRep": "queue_rep"})

    with pytest.raises(ValueError):
        parse_models_init(rendered)


def test_facade_aliases_are_named_after_the_operation_module() -> None:
    assert _facade.operation_module_alias("api.queues.update_queue") == "_op_update_queue"
    for facade in _FACADES:
        source = facade.read_text(encoding="utf-8")
        assert not re.search(r"\b_op\d+\b", source), f"{facade.name} still numbers its aliases"
        assert "_LazyOp(" in source


def test_two_operation_modules_with_one_name_stop_generation(tmp_path: Path) -> None:
    body = "def sync(*, client):\n    ...\n"
    for tag in ("first", "second"):
        package = tmp_path / "api" / tag
        package.mkdir(parents=True)
        (package / "do_thing.py").write_text(body, encoding="utf-8")
    index = {
        "do_thing": {"module": "api.first.do_thing", "callable": "sync"},
        "do_thing_again": {"module": "api.second.do_thing", "callable": "sync"},
    }
    (tmp_path / "_operation_index.py").write_text(f"OPERATION_INDEX = {index!r}\n")

    with pytest.raises(ValueError, match="_op_do_thing"):
        _facade.render_facade_module("files", tmp_path)


def test_an_unset_default_does_not_name_the_operation_module() -> None:
    rendered = _facade._qualify_default_expression("UNSET", module_alias="_op_update_queue")

    assert rendered == "_types.UNSET"
    for facade in _FACADES:
        assert not re.search(r"= _op_\w+\.UNSET", facade.read_text(encoding="utf-8")), facade.name


# _LazyOp


def test_lazy_op_imports_on_first_attribute_and_keeps_the_module() -> None:
    lazy = _LazyOp("json.decoder")

    assert "not loaded" in repr(lazy)
    assert lazy.JSONDecoder is sys.modules["json.decoder"].JSONDecoder
    assert "loaded" in repr(lazy) and "not loaded" not in repr(lazy)
    with pytest.raises(AttributeError):
        _ = lazy.no_such_name


def test_lazy_op_resolves_to_one_module_from_many_threads() -> None:
    lazy = _LazyOp("sasvi._generated.alerts.api.queues.update_queue")
    seen: list[object] = []
    start = threading.Barrier(8)

    def resolve() -> None:
        start.wait()
        seen.append(lazy.sync_detailed)

    threads = [threading.Thread(target=resolve) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(seen) == 8
    assert len({id(item) for item in seen}) == 1


# Import state, in a fresh interpreter


@pytest.mark.parametrize("facade", [path.stem for path in _FACADES])
def test_importing_a_facade_loads_no_operation_module_and_no_model(facade: str) -> None:
    state = _probe(
        _BARE_PACKAGE
        + _COUNT
        + f"import sasvi.api.{facade}\n"
        + f"print(json.dumps({{'ops': loaded('sasvi._generated.{facade}.api.'), "
        + "'models': loaded('sasvi._generated.', '.models.')}))"
    )

    assert state == {"ops": [], "models": []}


def test_a_type_hint_lookup_loads_the_one_operation_it_needs() -> None:
    state = _probe(
        _BARE_PACKAGE
        + _COUNT
        + "import typing\n"
        + "from sasvi.api.alerts import AlertsAPI\n"
        + "hints = typing.get_type_hints(AlertsAPI.update_queue)\n"
        + "ops = [m for m in loaded('sasvi._generated.alerts.api.') if m.count('.') == 5]\n"
        + "print(json.dumps({'ops': ops, 'body': str(hints['body'])}))"
    )

    assert state["ops"] == ["sasvi._generated.alerts.api.queues.update_queue"]
    assert "QueueRep" in state["body"]


def test_every_lazy_alias_names_a_module_that_exists() -> None:
    state = _probe(
        "import importlib, json\n"
        "from sasvi.api._namespace import _LazyOp\n"
        "bad, count = [], 0\n"
        f"for name in {[path.stem for path in _FACADES]!r}:\n"
        "    module = importlib.import_module(f'sasvi.api.{name}')\n"
        "    for alias, value in vars(module).items():\n"
        "        if isinstance(value, _LazyOp):\n"
        "            count += 1\n"
        "            try:\n"
        "                value.sync_detailed\n"
        "            except Exception as exc:\n"
        "                bad.append(f'{name}.{alias}: {exc!r}')\n"
        "print(json.dumps({'bad': bad, 'count': count}))"
    )

    assert state["bad"] == []
    assert state["count"] > 500


@pytest.mark.parametrize("service", _MODEL_SERVICES)
def test_a_types_module_loads_a_model_when_it_is_named(service: str) -> None:
    state = _probe(
        _BARE_PACKAGE
        + _COUNT
        + f"import sasvi.types.{service} as public\n"
        + f"import sasvi._generated.{service}.models as generated\n"
        + f"import sasvi._generated.{service}.types as wire\n"
        + "from sasvi.types._forward import _RENAMED_MODELS\n"
        + f"renamed = _RENAMED_MODELS.get({service!r}, {{}})\n"
        + f"before = loaded('sasvi._generated.{service}.models.')\n"
        + "name = generated.__all__[0]\n"
        + "value = getattr(public, name)\n"
        + f"after = loaded('sasvi._generated.{service}.models.')\n"
        + "print(json.dumps({'before': before, 'after': len(after),\n"
        + "  'total': len(generated.__all__),\n"
        + "  'same': value is getattr(generated, name),\n"
        + "  'module': value.__module__,\n"
        + "  'submodule': generated._LAZY[name],\n"
        + "  'all_models': list(public.__all__)\n"
        + "    == [*wire.__all__, *(renamed.get(n, n) for n in generated.__all__)],\n"
        + "  'dir_has': name in dir(public) and name in dir(generated),\n"
        + "  'cached': name in vars(public) and name in vars(generated)}))"
    )

    assert state["before"] == []
    assert 0 < state["after"] < state["total"]
    assert state["same"] and state["all_models"] and state["dir_has"] and state["cached"]
    assert state["module"] == f"sasvi._generated.{service}.models.{state['submodule']}"


def test_a_lazily_loaded_model_keeps_isinstance_pickling_and_its_module() -> None:
    state = _probe(
        "import json, pickle\n"
        "from sasvi.types.alerts import QueueRep\n"
        "from sasvi._generated.alerts.models.queue_rep import QueueRep as Direct\n"
        "import sasvi._generated.alerts.models as generated\n"
        "queue = QueueRep.from_dict({'queueId': 'q1', 'queueName': 'Ops'})\n"
        "copy = pickle.loads(pickle.dumps(queue))\n"
        "print(json.dumps({'same': QueueRep is Direct is generated.QueueRep,\n"
        "  'isinstance': isinstance(queue, Direct) and isinstance(copy, QueueRep),\n"
        "  'round_trip': type(copy) is QueueRep and copy.queue_name == 'Ops'\n"
        "    and pickle.loads(pickle.dumps(QueueRep)) is QueueRep,\n"
        "  'module': QueueRep.__module__, 'qualname': QueueRep.__qualname__}))"
    )

    assert state == {
        "same": True,
        "isinstance": True,
        "round_trip": True,
        "module": "sasvi._generated.alerts.models.queue_rep",
        "qualname": "QueueRep",
    }


def test_an_unknown_model_name_is_an_attribute_error_and_star_import_still_works() -> None:
    state = _probe(
        "import json\n"
        "import sasvi.types.sand as public, sasvi._generated.sand.models as generated\n"
        "errors = []\n"
        "for module in (public, generated):\n"
        "    try:\n"
        "        module.NoSuchModel\n"
        "    except AttributeError as exc:\n"
        "        errors.append('NoSuchModel' in str(exc))\n"
        "namespace = {}\n"
        "exec('from sasvi.types.sand import *', namespace)\n"
        "print(json.dumps({'errors': errors,\n"
        "  'star': all(name in namespace for name in generated.__all__)}))"
    )

    assert state == {"errors": [True, True], "star": True}


def test_the_op_module_seam_imports_the_module_it_is_asked_for() -> None:
    state = _probe(
        _BARE_PACKAGE
        + _COUNT
        + "import sasvi.api\n"
        + "before = loaded('sasvi._generated.sand.api.')\n"
        + "module = sasvi.api.op_module('graph_search')\n"
        + "print(json.dumps({'before': before, 'name': module.__name__,\n"
        + "  'kwargs': hasattr(module, '_get_kwargs')}))"
    )

    assert state["before"] == []
    assert state["name"] == "sasvi._generated.sand.api.network.graph_search"
    assert state["kwargs"] is True
