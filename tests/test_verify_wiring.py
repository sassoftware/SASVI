# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Report-only gate wiring.

The local gate ``tools.verify`` must invoke two advisory checks -- the
live-coverage surface check and the generated-API-reference drift check -- and
must surface a detected gap/drift as a WARNING *without* ever changing its exit
code. These tests pin that contract offline and fast: the real pydoc-markdown
render and the real coverage scan are monkeypatched out wherever ``main()`` is
exercised, so nothing here touches the network, a tenant, or a subprocess.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from tools import live_coverage_check, verify

_MAINTENANCE_DOC = verify.ROOT / "website" / "docs" / "Contributing" / "Maintenance.md"


def _stub_run(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Replace ``verify.run`` with a recorder so no gate subprocess fires.

    Args:
        monkeypatch: Pytest monkeypatch fixture.

    Returns:
        The list that accumulates every command ``verify.main`` would have run.
    """
    commands: list[list[str]] = []
    monkeypatch.setattr(verify, "run", commands.append)
    return commands


def test_main_invokes_both_report_only_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    """``verify.main`` calls both advisory checks and still exits 0."""
    _stub_run(monkeypatch)
    calls: list[str] = []

    def _coverage(root: object = verify.ROOT) -> list[str]:
        calls.append("coverage")
        return []

    def _drift(root: object = verify.ROOT) -> str | None:
        calls.append("drift")
        return None

    monkeypatch.setattr(live_coverage_check, "report_public_surface_gaps", _coverage)
    monkeypatch.setattr(verify, "_api_ref_drift", _drift)

    assert verify.main() == 0
    assert calls == ["coverage", "drift"]


def test_seeded_coverage_gap_warns_without_failing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A live-coverage gap prints a WARN but leaves the exit code at 0."""
    _stub_run(monkeypatch)
    monkeypatch.setattr(
        live_coverage_check,
        "report_public_surface_gaps",
        lambda root=verify.ROOT: ["FakeExportedSymbol"],
    )
    monkeypatch.setattr(verify, "_api_ref_drift", lambda root=verify.ROOT: None)

    exit_code = verify.main()
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "WARN" in out
    assert "FakeExportedSymbol" in out
    assert "live-waiver" in out


def test_seeded_api_ref_drift_warns_without_failing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Detected API-reference drift prints a WARN but keeps the exit code at 0."""
    _stub_run(monkeypatch)
    monkeypatch.setattr(
        live_coverage_check, "report_public_surface_gaps", lambda root=verify.ROOT: []
    )
    monkeypatch.setattr(
        verify,
        "_api_ref_drift",
        lambda root=verify.ROOT: "website/docs/api/generated is stale: sasvi/handles.md",
    )

    exit_code = verify.main()
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "WARN" in out
    assert "stale" in out
    assert "sasvi/handles.md" in out


def test_coverage_analysis_error_is_non_fatal(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An exception inside the coverage scan warns instead of failing the gate."""
    _stub_run(monkeypatch)

    def _boom(root: object = verify.ROOT) -> list[str]:
        raise RuntimeError("scan blew up")

    monkeypatch.setattr(live_coverage_check, "report_public_surface_gaps", _boom)
    monkeypatch.setattr(verify, "_api_ref_drift", lambda root=verify.ROOT: None)

    exit_code = verify.main()
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "WARN" in out
    assert "skipped" in out


def test_drift_analysis_error_is_non_fatal(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An exception inside the drift check warns instead of failing the gate."""
    _stub_run(monkeypatch)
    monkeypatch.setattr(
        live_coverage_check, "report_public_surface_gaps", lambda root=verify.ROOT: []
    )

    def _boom(root: object = verify.ROOT) -> str | None:
        raise RuntimeError("pydoc exploded")

    monkeypatch.setattr(verify, "_api_ref_drift", _boom)

    exit_code = verify.main()
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "WARN" in out


def test_api_ref_drift_skips_when_tool_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    """When pydoc-markdown is missing, the drift check skips-with-warn (no crash)."""
    monkeypatch.setattr(verify, "_find_pydoc_markdown", lambda: None)

    message = verify._api_ref_drift(verify.ROOT)

    assert message is not None
    assert "pydoc-markdown is not installed" in message


def test_report_public_surface_gaps_flags_unreferenced_symbol(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    """The static scan flags an exported symbol that no live test references.

    Uses a throwaway repo so the fabricated symbol names do not leak into the
    real ``tests/`` corpus (which would include this very file).
    """
    from pathlib import Path

    repo = Path(str(tmp_path))
    (repo / "tests" / "live").mkdir(parents=True)
    (repo / "tests" / "live" / "test_seed_live.py").write_text(
        "from sasvi import SVIClient\n\n\ndef test_uses_client() -> None:\n    assert SVIClient\n",
        encoding="utf-8",
    )
    import sasvi

    monkeypatch.setattr(sasvi, "__all__", ["SVIClient", "UnreferencedSymbol"])
    monkeypatch.setattr(live_coverage_check, "public_write_methods", dict)

    gaps = live_coverage_check.report_public_surface_gaps(repo)

    # SVIClient is referenced by the seeded live test; the fabricated name is not.
    assert "UnreferencedSymbol" in gaps
    assert "SVIClient" not in gaps


def test_report_public_surface_gaps_ignores_offline_only_references(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    # An offline test used to count as live evidence, which is the whole
    # accounting error. Only tests/live may clear a symbol.
    from pathlib import Path

    repo = Path(str(tmp_path))
    (repo / "tests" / "live").mkdir(parents=True)
    (repo / "tests" / "test_offline.py").write_text(
        "from sasvi import OfflineOnlySymbol\n\n\n"
        "def test_x() -> None:\n    assert OfflineOnlySymbol\n",
        encoding="utf-8",
    )
    import sasvi

    monkeypatch.setattr(sasvi, "__all__", ["OfflineOnlySymbol"])
    monkeypatch.setattr(live_coverage_check, "public_write_methods", dict)

    assert live_coverage_check.report_public_surface_gaps(repo) == ["OfflineOnlySymbol"]


def test_report_public_surface_gaps_ignores_prose_mentions(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    # A name in a docstring is documentation, not an exercised call.
    from pathlib import Path

    repo = Path(str(tmp_path))
    (repo / "tests" / "live").mkdir(parents=True)
    (repo / "tests" / "live" / "test_seed_live.py").write_text(
        '"""This module would test MentionedSymbol one day."""\n\n\n'
        "def test_x() -> None:\n    pass\n",
        encoding="utf-8",
    )
    import sasvi

    monkeypatch.setattr(sasvi, "__all__", ["MentionedSymbol"])
    monkeypatch.setattr(live_coverage_check, "public_write_methods", dict)

    assert live_coverage_check.report_public_surface_gaps(repo) == ["MentionedSymbol"]


def test_report_public_surface_gaps_honours_live_waiver(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    """A symbol named on a ``# live-waiver:`` line is not reported as a gap."""
    import textwrap
    from pathlib import Path

    repo = Path(str(tmp_path))
    (repo / "tests" / "live").mkdir(parents=True)
    (repo / "tests" / "test_seed.py").write_text(
        textwrap.dedent(
            '''
            # live-waiver: WaivedSymbol -- pure local contract, no tenant needed
            """A waiver in prose is not a waiver: UnwaivedSymbol live-waiver: no."""


            def test_noop() -> None:
                pass
            '''
        ),
        encoding="utf-8",
    )
    import sasvi

    monkeypatch.setattr(sasvi, "__all__", ["WaivedSymbol", "UnwaivedSymbol"])
    monkeypatch.setattr(live_coverage_check, "public_write_methods", dict)

    gaps = live_coverage_check.report_public_surface_gaps(repo)

    # The waiver is read from the comment; prose is not honoured.
    assert "WaivedSymbol" not in gaps
    assert "UnwaivedSymbol" in gaps


def test_report_public_surface_gaps_reads_a_wrapped_waiver(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    # Only the marker's own line was read, so the repo's own two-line
    # waivers silently waived their first line and nothing else.
    import textwrap
    from pathlib import Path

    repo = Path(str(tmp_path))
    (repo / "tests" / "live").mkdir(parents=True)
    (repo / "tests" / "test_seed.py").write_text(
        textwrap.dedent(
            """
            # live-waiver: FirstSymbol, SecondSymbol,
            # ThirdSymbol -- all three are builders with no request of their own,
            # unlike ReasonOnlySymbol which is named only in this reason.
            def test_noop() -> None:
                pass
            """
        ),
        encoding="utf-8",
    )
    import sasvi

    monkeypatch.setattr(
        sasvi,
        "__all__",
        ["FirstSymbol", "SecondSymbol", "ThirdSymbol", "ReasonOnlySymbol"],
    )
    monkeypatch.setattr(live_coverage_check, "public_write_methods", dict)

    # The reason text must not waive anything, or prose becomes a waiver.
    assert live_coverage_check.report_public_surface_gaps(repo) == ["ReasonOnlySymbol"]


def test_a_waiver_without_a_reason_waives_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    # Without the `--` there is no way to tell names from prose, so
    # honouring the whole comment would let a reason waive a symbol.
    import textwrap
    from pathlib import Path

    repo = Path(str(tmp_path))
    (repo / "tests" / "live").mkdir(parents=True)
    (repo / "tests" / "test_seed.py").write_text(
        textwrap.dedent(
            """
            # live-waiver: NamedSymbol is covered elsewhere, and so is OtherSymbol
            def test_noop() -> None:
                pass
            """
        ),
        encoding="utf-8",
    )
    import sasvi

    monkeypatch.setattr(sasvi, "__all__", ["NamedSymbol", "OtherSymbol"])
    monkeypatch.setattr(live_coverage_check, "public_write_methods", dict)

    assert live_coverage_check.report_public_surface_gaps(repo) == [
        "NamedSymbol",
        "OtherSymbol",
    ]


def test_maintenance_doc_lists_every_verify_step() -> None:
    """The documented gate must be the gate.

    Maintenance.md listed six steps when `tools.verify` ran eight, so two gates
    a maintainer is told to trust were invisible in the docs.
    """
    import re

    source = (verify.ROOT / "tools" / "verify.py").read_text(encoding="utf-8")
    steps = set(re.findall(r'run\(\[sys\.executable, "-m", "([a-z_.]+)"', source))
    doc = (
        (verify.ROOT / "website" / "docs" / "Contributing" / "Maintenance.md")
        .read_text(encoding="utf-8")
        .lower()
    )

    missing = sorted(step for step in steps if step not in doc)
    assert not missing, f"Maintenance.md does not mention these verify steps: {missing}"


def test_maintenance_doc_lists_every_raw_api_service() -> None:
    # The doc named four of the seven `client.api.*` facades, which reads as a
    # complete list and is not one.
    import dataclasses

    from sasvi.api import APINamespace

    doc = _MAINTENANCE_DOC.read_text(encoding="utf-8")
    missing = sorted(
        field.name
        for field in dataclasses.fields(APINamespace)
        if f"client.api.{field.name}" not in doc
    )
    assert not missing, f"Maintenance.md omits raw facades: {missing}"


def test_maintenance_doc_documents_release_acceptance() -> None:
    # `live_verified_on` claims a tenant ran the code; the steps that justify
    # setting it have to be written down somewhere.
    doc = _MAINTENANCE_DOC.read_text(encoding="utf-8")
    # The three overlapping release checklists became one ordered runbook.
    assert "## Release runbook" in doc
    for required in ("tools.wheel_smoke", "capability_report-", "git_dirty", "live_verified_on"):
        assert required in doc, f"Release runbook does not mention {required}"


def test_skip_specs_skips_only_the_two_spec_steps(monkeypatch: pytest.MonkeyPatch) -> None:
    commands = _stub_run(monkeypatch)
    monkeypatch.setattr(
        live_coverage_check, "report_public_surface_gaps", lambda root=verify.ROOT: []
    )
    monkeypatch.setattr(verify, "_api_ref_drift", lambda root=verify.ROOT: None)

    assert verify.main() == 0
    full = list(commands)
    commands.clear()
    assert verify.main(["--skip-specs"]) == 0

    spec_steps = [
        [sys.executable, "-m", "tools.generate_sdk", flag] for flag in ("--fetch", "--check")
    ]
    assert full == spec_steps + commands


def test_main_command_sequence_is_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    """The hard gate steps still run in order; advisories add no gate commands."""
    commands = _stub_run(monkeypatch)
    monkeypatch.setattr(
        live_coverage_check, "report_public_surface_gaps", lambda root=verify.ROOT: []
    )
    monkeypatch.setattr(verify, "_api_ref_drift", lambda root=verify.ROOT: None)

    assert verify.main() == 0
    assert [sys.executable, "-m", "tools.coverage_check"] in commands
    assert [sys.executable, "-m", "build", "--no-isolation"] in commands
    # The advisories must not smuggle extra subprocess gate steps.
    assert [sys.executable, "-m", "pytest"] not in commands


def test_gate_type_checks_the_typing_consumer() -> None:
    """mypy must run over tests/type_checks, or its assertions check nothing.

    The module asserts what `client.api.*` promises a type checker. If the gate
    stops running mypy on it, a regression to unannotated proxies passes
    silently.
    """
    source = (verify.ROOT / "tools" / "verify.py").read_text(encoding="utf-8")
    assert '"mypy", "src/sasvi", "tests/type_checks"' in source
    assert (verify.ROOT / "tests" / "type_checks" / "raw_api.py").is_file()


def test_mypy_analyses_the_generated_package() -> None:
    # `follow_imports = "skip"` made every generated model `Any`, so the raw
    # facades' annotations would have resolved to nothing and asserted nothing.
    import tomllib

    with (verify.ROOT / "pyproject.toml").open("rb") as handle:
        config = tomllib.load(handle)
    overrides = config["tool"]["mypy"]["overrides"]
    generated = next(override for override in overrides if "sasvi._generated" in override["module"])
    assert generated["follow_imports"] == "silent"
    assert generated["ignore_errors"] is True
    # sasvi.api must not be excluded any more: it is the surface being typed.
    assert "sasvi/api" not in config["tool"]["mypy"]["exclude"]
    assert not [o for o in overrides if "sasvi.api" in o["module"]]


def test_gate_warns_about_typed_packages_outside_the_lock() -> None:
    """The gate must name the package that poisoned the type check.

    Three consecutive reviews reported ``tools.verify`` stopping at
    ``numpy/__init__.pyi:737`` and read it as a defect in this repository.
    NumPy is not a dependency here; ``pandas`` had been hand-installed into one
    developer venv and brought it along. The error named the stub, never the
    package that pulled it in.
    """
    from tools import check_environment, verify

    source = (verify.ROOT / "tools" / "verify.py").read_text(encoding="utf-8")
    assert "warn_ambient_packages()" in source, (
        "The environment advisory must run as part of the gate"
    )
    # It runs first, so the warning is on screen before mypy can fail.
    assert source.index("warn_ambient_packages()") < source.index("tools.generate_sdk"), (
        "The advisory is useless after the step it explains"
    )
    assert hasattr(check_environment, "advisory_message")
    assert hasattr(verify, "warn_ambient_packages")


def test_the_environment_advisory_never_fails_the_gate(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An extended developer environment is a warning, never a blocked gate."""
    from tools import verify

    monkeypatch.setattr(
        verify.check_environment,
        "advisory_message",
        lambda root=None: "this environment carries typed packages uv.lock does not pin:\n  numpy",
    )

    verify.warn_ambient_packages()

    printed = capsys.readouterr().out
    assert "WARN [report-only]" in printed
    assert "numpy" in printed


def test_the_environment_advisory_survives_a_broken_check(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An advisory that raises must not take the gate down with it."""
    from tools import verify

    def _boom(root: object = None) -> str:
        raise RuntimeError("metadata is unreadable")

    monkeypatch.setattr(verify.check_environment, "advisory_message", _boom)

    verify.warn_ambient_packages()

    assert "skipped" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Comments come from the tokenizer, a waiver's run ends with its block,
# and the gap report walks the public write methods
# ---------------------------------------------------------------------------


def _seed_repo(tmp_path: object, seed: str, live: str = "") -> Path:
    import textwrap

    repo = Path(str(tmp_path))
    (repo / "tests" / "live").mkdir(parents=True)
    (repo / "src" / "sasvi").mkdir(parents=True)
    (repo / "tests" / "test_seed.py").write_text(textwrap.dedent(seed), encoding="utf-8")
    if live:
        (repo / "tests" / "live" / "test_seed_live.py").write_text(
            textwrap.dedent(live), encoding="utf-8"
        )
    return repo


def test_a_waiver_inside_a_string_literal_is_not_a_waiver(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    """The marker was searched on raw lines, so a quoted waiver counted."""
    import sasvi

    repo = _seed_repo(
        tmp_path,
        '''
        MESSAGE = "see # live-waiver: Qux -- not a comment"
        """Module prose. # live-waiver: Quux -- still prose."""


        def test_noop() -> None:
            pass
        ''',
    )
    monkeypatch.setattr(sasvi, "__all__", ["Qux", "Quux"])
    monkeypatch.setattr(live_coverage_check, "public_write_methods", dict)

    assert live_coverage_check.report_public_surface_gaps(repo) == ["Quux", "Qux"]


def test_a_separator_on_a_later_unrelated_comment_waives_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    """The continuation ran on until any line carried ``--``.

    A reason-less waiver followed by an unrelated note and a ``# ----`` ruler
    waived Foo, Bar and Baz. The run now ends at the ruler and at the first
    line that is not a whole-line comment, and a trailing comment after code
    does not continue it.
    """
    import sasvi

    repo = _seed_repo(
        tmp_path,
        """
        # live-waiver: Foo
        # Unrelated note that mentions Bar and Baz.
        # ---- section ----
        # live-waiver: Corge
        x = 1  # trailing -- comment
        # live-waiver: Grault
        # wraps onto this line -- and ends here, not at Garply
        def test_noop() -> None:
            pass
        """,
    )
    monkeypatch.setattr(sasvi, "__all__", ["Foo", "Bar", "Baz", "Corge", "Grault", "Garply"])
    monkeypatch.setattr(live_coverage_check, "public_write_methods", dict)

    assert live_coverage_check.report_public_surface_gaps(repo) == [
        "Bar",
        "Baz",
        "Corge",
        "Foo",
        "Garply",
    ]


def test_dashes_inside_the_names_and_the_reason_are_handled(tmp_path: object) -> None:
    """``Alpha--Beta -- reason`` waives Alpha only; a URL in the reason waives nothing."""
    import textwrap
    from pathlib import Path

    source = textwrap.dedent(
        """
        # live-waiver: Alpha--Beta -- reason
        # live-waiver: Gamma -- see https://example.test/a--b and --flag yes
        """
    )
    path = Path(str(tmp_path)) / "seed.py"
    path.write_text(source, encoding="utf-8")

    assert live_coverage_check._waived_names([path]) == {"Alpha", "Gamma"}


def test_a_dotted_waiver_waives_one_method_of_one_class(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    """``Class.method`` waives that method; a bare class name waives the class."""
    import sasvi

    repo = _seed_repo(
        tmp_path,
        """
        # live-waiver: Alerts.ingest, Shapes -- not exercisable on the shared tenant
        # live-waiver: delete_all -- removes every row
        def test_noop() -> None:
            pass
        """,
    )
    monkeypatch.setattr(sasvi, "__all__", [])
    monkeypatch.setattr(
        live_coverage_check,
        "public_write_methods",
        lambda: {
            "Alerts": ["ingest", "ingest_preview"],
            "Shapes": ["delete_all", "upload"],
            "Synonyms": ["clear", "delete_all"],
        },
    )

    assert live_coverage_check.report_public_surface_gaps(repo) == [
        "Alerts.ingest_preview",
        "Synonyms.clear",
    ]


def test_a_live_reference_credits_the_sync_async_twin(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    """Naming ``clear_fields`` live covers ``clear_fields_async`` and vice versa."""
    import sasvi

    repo = _seed_repo(
        tmp_path,
        "def test_noop() -> None:\n    pass\n",
        live="""
        def test_live(document, collection) -> None:
            document.clear_fields("note")
            collection.bulk_upsert_links_async([])
        """,
    )
    monkeypatch.setattr(sasvi, "__all__", [])
    monkeypatch.setattr(
        live_coverage_check,
        "public_write_methods",
        lambda: {
            "Document": ["apply_update", "clear_fields", "clear_fields_async"],
            "DocumentCollection": ["bulk_upsert_links"],
        },
    )

    assert live_coverage_check.report_public_surface_gaps(repo) == ["Document.apply_update"]


def test_waivers_are_read_from_the_handwritten_source_too(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    import textwrap

    import sasvi

    repo = _seed_repo(tmp_path, "def test_noop() -> None:\n    pass\n")
    (repo / "src" / "sasvi" / "thing.py").write_text(
        textwrap.dedent(
            """
            class Thing:
                def put(self):
                    # live-waiver: Thing.put -- same request as get, which is live
                    return None
            """
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(sasvi, "__all__", [])
    monkeypatch.setattr(live_coverage_check, "public_write_methods", lambda: {"Thing": ["put"]})

    assert live_coverage_check.report_public_surface_gaps(repo) == []


def test_the_walker_lists_write_methods_of_public_classes_only() -> None:
    methods = live_coverage_check.public_write_methods()

    assert "clear_fields" in methods["Document"]
    assert "refresh" not in methods["Document"]
    assert "ingest" in methods["AlertsService"]
    assert "cancel_many_async" in methods["WorkflowsService"]
    assert "SVIError" not in methods
    assert "AlertsAPI" not in methods
    for class_name, names in methods.items():
        assert not class_name.startswith("_")
        assert all(live_coverage_check._is_write_method(name) for name in names)


def test_the_repository_has_no_live_coverage_gap() -> None:
    """Every public write method has a live reference or a waiver.

    The audit found 50 write methods with neither. The live-coverage rule is
    enforced here, not only reported by ``tools.verify``.
    """
    assert live_coverage_check.report_public_surface_gaps() == []


def test_the_environment_advisory_names_a_locked_package_at_another_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A name-only comparison called pytest-benchmark 5.3.0 "in the lock"."""
    from tools import check_environment

    monkeypatch.setattr(
        check_environment,
        "locked_versions",
        lambda root=None: {"pytest-benchmark": {"5.2.3"}, "httpx2": {"0.28.1", "0.27.2"}},
    )
    drifted = check_environment.version_mismatches(
        installed={"pytest_benchmark": "5.3.0", "httpx2": "0.27.2", "numpy": "2.0.0", "pip": "25.0"}
    )
    assert drifted == ["pytest-benchmark 5.3.0 (lock pins 5.2.3)"]

    monkeypatch.setattr(check_environment, "ambient_typed_distributions", lambda root=None: [])
    monkeypatch.setattr(
        check_environment, "version_mismatches", lambda root=None, installed=None: drifted
    )
    message = check_environment.advisory_message()
    assert message is not None
    assert "pytest-benchmark 5.3.0 (lock pins 5.2.3)" in message
    assert "uv venv .venv" in message

    monkeypatch.setattr(
        check_environment, "version_mismatches", lambda root=None, installed=None: []
    )
    assert check_environment.advisory_message() is None


def test_the_committed_lock_is_readable_by_the_version_check() -> None:
    from tools import check_environment

    locked = check_environment.locked_versions()
    assert "pytest" in locked and "httpx2" in locked
    assert all(versions for versions in locked.values())
