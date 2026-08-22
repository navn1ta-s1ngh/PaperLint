"""CLI tests, run through real subprocesses invoking ``python -m
paperlint_engine`` -- not by calling ``cli.main()`` in-process, for
everything except the one exit-code-3 case that specifically needs to
monkeypatch the check registry (subprocess isolation makes that
impossible, so that one test calls ``main()`` directly instead; see its
own docstring).

Most subprocess invocations run with ``cwd=REPO_ROOT`` out of habit, not
necessity -- ``--template`` resolution has been working-directory
independent since Phase 2 (bundled specs are loaded via
``importlib.resources``, never a path resolved against the current
working directory; see ``cli.py``'s module docstring). See
``test_template_resolves_from_a_working_directory_other_than_repo_root``
below for the test that actually proves that independence, by invoking
from a directory that is provably not the repo root.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

FIXTURES_DIR = Path(__file__).parent / "fixtures"
REPO_ROOT = Path(__file__).resolve().parents[3]

_EXIT_OK = 0
_EXIT_ISSUES_FOUND = 1
_EXIT_INPUT_OR_SPEC_ERROR = 2
_EXIT_RULE_ERRORS = 3


def _run_cli(*args: str, cwd: Path = REPO_ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "paperlint_engine", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


# --------------------------------------------------------------------------
# Exit codes on real fixtures
# --------------------------------------------------------------------------


def test_ieee_valid_fixture_has_zero_issues_and_exit_0():
    result = _run_cli(str(FIXTURES_DIR / "ieee-valid.docx"), "--template", "ieee")
    assert result.returncode == _EXIT_OK
    assert "No issues found." in result.stdout


def test_elsevier_valid_fixture_has_zero_issues_and_exit_0():
    result = _run_cli(str(FIXTURES_DIR / "elsevier-valid.docx"), "--template", "elsevier")
    assert result.returncode == _EXIT_OK
    assert "No issues found." in result.stdout


def test_ieee_invalid_fixture_reports_issues_and_exit_1():
    result = _run_cli(str(FIXTURES_DIR / "ieee-invalid.docx"), "--template", "ieee")
    assert result.returncode == _EXIT_ISSUES_FOUND

    output = _run_cli(
        str(FIXTURES_DIR / "ieee-invalid.docx"), "--template", "ieee", "--output", "json"
    )
    data = json.loads(output.stdout)
    assert len({issue["rule_id"] for issue in data["issues"]}) >= 6


def test_missing_file_is_input_error_exit_2():
    result = _run_cli(str(FIXTURES_DIR / "does-not-exist.docx"), "--template", "ieee")
    assert result.returncode == _EXIT_INPUT_OR_SPEC_ERROR
    assert "input error" in result.stderr
    assert result.stdout == ""


def test_malformed_spec_is_spec_error_exit_2_with_no_partial_result(tmp_path):
    bad_spec = tmp_path / "bad-spec.yaml"
    bad_spec.write_text("not: [valid: yaml: at all\n")

    result = _run_cli(str(FIXTURES_DIR / "ieee-valid.docx"), "--spec", str(bad_spec))
    assert result.returncode == _EXIT_INPUT_OR_SPEC_ERROR
    assert "spec error" in result.stderr
    assert result.stdout == ""  # no partial LintResult printed


def test_unknown_template_fails_clearly_exit_2():
    result = _run_cli(str(FIXTURES_DIR / "ieee-valid.docx"), "--template", "does-not-exist")
    assert result.returncode == _EXIT_INPUT_OR_SPEC_ERROR
    assert "unknown template" in result.stderr


# --------------------------------------------------------------------------
# --template resolution
# --------------------------------------------------------------------------


def test_template_resolves_for_both_shipped_templates():
    ieee = _run_cli(str(FIXTURES_DIR / "ieee-valid.docx"), "--template", "ieee")
    elsevier = _run_cli(str(FIXTURES_DIR / "elsevier-valid.docx"), "--template", "elsevier")
    assert ieee.returncode == _EXIT_OK
    assert elsevier.returncode == _EXIT_OK


def test_template_resolves_from_a_working_directory_other_than_repo_root(tmp_path):
    """The concrete regression test for Phase 2's specs-as-package-data
    fix: invoked from a directory that is provably not (an ancestor of)
    the repo root, using an absolute path to the fixture, ``--template``
    must still resolve against the specs bundled *inside* the installed
    package rather than a ``./specs`` resolved against ``cwd``.
    """

    assert not str(FIXTURES_DIR).startswith(str(tmp_path))

    result = _run_cli(
        str((FIXTURES_DIR / "ieee-valid.docx").resolve()), "--template", "ieee", cwd=tmp_path
    )
    assert result.returncode == _EXIT_OK, result.stderr
    assert "No issues found." in result.stdout


# --------------------------------------------------------------------------
# --output json
# --------------------------------------------------------------------------


def test_json_output_is_valid_json_with_nothing_else_on_stdout():
    result = _run_cli(
        str(FIXTURES_DIR / "ieee-invalid.docx"), "--template", "ieee", "--output", "json"
    )
    data = json.loads(result.stdout)  # raises if anything but pure JSON is on stdout
    assert list(data.keys()) == [
        "schema_version",
        "engine_version",
        "spec_version",
        "template_id",
        "template_name",
        "document",
        "status",
        "summary",
        "issues",
        "skipped_rules",
        "rule_errors",
    ]


def test_json_output_matches_golden_schema_fields():
    result = _run_cli(
        str(FIXTURES_DIR / "ieee-invalid.docx"), "--template", "ieee", "--output", "json"
    )
    data = json.loads(result.stdout)
    golden = json.loads((Path(__file__).parent / "expected" / "ieee-invalid.json").read_text())
    assert data == golden


# --------------------------------------------------------------------------
# --output html
# --------------------------------------------------------------------------


def test_html_output_matches_golden_file_and_exits_0_regardless_of_issues():
    """``ieee-invalid.docx`` has issues under ``--output json``/``text``
    (exit 1) but html rendering never lints -- exit is always 0 here
    unless the file itself can't be read (see ``cli.py``'s docstring).
    """

    result = _run_cli(
        str(FIXTURES_DIR / "ieee-invalid.docx"), "--template", "ieee", "--output", "html"
    )
    assert result.returncode == _EXIT_OK
    golden = (Path(__file__).parent / "expected" / "ieee-invalid.html").read_text()
    assert result.stdout == golden


def test_html_output_requires_a_template_like_every_other_output_mode():
    result = _run_cli(str(FIXTURES_DIR / "ieee-invalid.docx"), "--output", "html")
    assert result.returncode != _EXIT_OK
    assert "--template" in result.stderr or "required" in result.stderr.lower()


# --------------------------------------------------------------------------
# 1D.0 invariant, through the full CLI path
# --------------------------------------------------------------------------


def test_valid_fixtures_have_no_scope_not_found_skips_via_cli():
    for docx, template in (("ieee-valid.docx", "ieee"), ("elsevier-valid.docx", "elsevier")):
        result = _run_cli(str(FIXTURES_DIR / docx), "--template", template, "--output", "json")
        data = json.loads(result.stdout)
        bad = [s for s in data["skipped_rules"] if s["reason"] == "scope_not_found"]
        assert bad == [], f"{docx}: unexpected scope_not_found skips: {bad}"


# --------------------------------------------------------------------------
# Determinism across processes
# --------------------------------------------------------------------------


def test_determinism_across_five_separate_processes():
    outputs = [
        _run_cli(
            str(FIXTURES_DIR / "ieee-invalid.docx"), "--template", "ieee", "--output", "json"
        ).stdout
        for _ in range(5)
    ]
    assert len(set(outputs)) == 1


# --------------------------------------------------------------------------
# rule_errors -> exit code 3 (in-process: needs to monkeypatch the check
# registry, which a subprocess can't observe)
# --------------------------------------------------------------------------


def test_rule_error_produces_exit_code_3(monkeypatch, capsys):
    from paperlint_engine.checks import registry
    from paperlint_engine.cli import main

    def _broken_check(nodes, rule):
        raise RuntimeError("boom")

    monkeypatch.setitem(registry._REGISTRY, "word_count", _broken_check)
    monkeypatch.chdir(REPO_ROOT)

    exit_code = main(
        [str(FIXTURES_DIR / "ieee-invalid.docx"), "--template", "ieee", "--output", "json"]
    )

    assert exit_code == _EXIT_RULE_ERRORS
    data = json.loads(capsys.readouterr().out)
    assert data["status"] == "completed_with_errors"
    assert any(e["rule_id"] == "IEEE-ABS-001" for e in data["rule_errors"])
