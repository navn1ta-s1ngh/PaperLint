"""The engine's command-line interface.

    paperlint paper.docx --template ieee-conference
    paperlint paper.docx --template ieee --output json     # alias
    paperlint paper.docx --template elsevier
    paperlint paper.docx --spec path/to/custom.yaml

``argparse`` only (standard library) -- the engine's claim is that it
runs offline from a shell with nothing but a file path; every
dependency added to the CLI weakens that claim for the one place a
user actually touches it directly.

## Template resolution is data-driven, and independent of the working
## directory (Phase 2, spec 2.0.a)

``--template`` does not look up a hardcoded name -> path table.
``rules.discover_templates`` scans a directory of ``*.yaml`` files and
indexes each by its own ``template_id`` *and* any ``aliases`` (Phase 2,
``rules/spec.py``). By default that directory is the specs shipped
*inside* the installed package (``paperlint_engine/specs/``, loaded via
``importlib.resources`` -- never a path resolved against the current
working directory). Through Phase 1D, ``--template`` only worked when
invoked from the repo root; a Celery worker's container ``WORKDIR`` or
wherever an API process happens to start would have broken it. ``--spec``
is unaffected either way -- it always accepted (and still accepts) an
arbitrary external path, bundled or not.

``--specs-dir`` remains as an explicit override (for pointing
``--template`` at a directory of custom specs instead of the bundled
ones) -- but resolving *bundled* specs never depends on where the
process happens to be running.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | No issues found |
| 1 | Lint issues found |
| 2 | Input or spec error |
| 3 | Completed, but at least one check raised (``rule_errors`` non-empty) |

Precedence when more than one applies: a degraded report (3) is worse
than a clean list of findings (1), which is worse than nothing to
report (0) -- checked in that order.

``--output json`` writes exactly one JSON document to stdout and
nothing else; every diagnostic (errors, the "no issues found" text
banner, etc.) goes to stderr in that mode so stdout stays parseable by
a machine reading it.

``--output html`` writes ``render_html``'s fragment for the document
and nothing else. It still requires ``--template``/``--spec`` like
every other output mode (uniform argument surface -- see
``_build_parser``), but the spec is only used to validate that
argument; no rule ever runs, so exit code is always 0 unless the input
file itself is unreadable (2) -- "found issues" (1) and "a rule broke"
(3) don't apply to a mode that never lints.
"""

from __future__ import annotations

import argparse
import json
import sys
from importlib.resources import as_file, files
from pathlib import Path

from paperlint_engine import InputError, SpecError, lint_document, load_spec, render_html
from paperlint_engine.enums import Severity
from paperlint_engine.lint_result import LintResult
from paperlint_engine.model.serialize import to_dict
from paperlint_engine.parser.docx_parser import parse_docx
from paperlint_engine.rules import discover_templates

_EXIT_OK = 0
_EXIT_ISSUES_FOUND = 1
_EXIT_INPUT_OR_SPEC_ERROR = 2
_EXIT_RULE_ERRORS = 3


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="paperlint",
        description="Deterministic linter for research paper manuscripts (.docx).",
    )
    parser.add_argument("docx_path", help="path to the .docx manuscript to lint")

    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--template", help="a template id or alias to lint against (see --specs-dir)"
    )
    source.add_argument("--spec", help="path to a rule spec YAML file, instead of --template")

    parser.add_argument(
        "--output",
        choices=["text", "json", "html"],
        default="text",
        help="report format (default: text)",
    )
    parser.add_argument(
        "--specs-dir",
        default=None,
        help="scan this directory for --template resolution instead of the bundled specs",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    try:
        if args.spec:
            spec = load_spec(args.spec)
        else:
            spec = _resolve_template(args.template, args.specs_dir)
            if spec is None:
                return _EXIT_INPUT_OR_SPEC_ERROR
    except SpecError as exc:
        print(f"paperlint: spec error: {exc}", file=sys.stderr)
        return _EXIT_INPUT_OR_SPEC_ERROR

    if args.output == "html":
        try:
            document = parse_docx(args.docx_path)
        except InputError as exc:
            print(f"paperlint: input error: {exc}", file=sys.stderr)
            return _EXIT_INPUT_OR_SPEC_ERROR
        print(render_html(document))
        return _EXIT_OK

    try:
        result = lint_document(args.docx_path, spec)
    except InputError as exc:
        print(f"paperlint: input error: {exc}", file=sys.stderr)
        return _EXIT_INPUT_OR_SPEC_ERROR

    if args.output == "json":
        print(json.dumps(to_dict(result), indent=2))
    else:
        _print_text_report(result)

    if result.rule_errors:
        return _EXIT_RULE_ERRORS
    if result.issues:
        return _EXIT_ISSUES_FOUND
    return _EXIT_OK


def _resolve_template(template: str, specs_dir_override: str | None):
    """Returns a loaded :class:`RuleSpec`, or ``None`` after printing a
    clear "unknown template" message to stderr. Raises :class:`SpecError`
    if a spec file matching the resolved template is itself invalid
    (propagated to ``main``'s own handler, same as ``--spec``).
    """

    if specs_dir_override is not None:
        templates = discover_templates(Path(specs_dir_override))
        source_label = specs_dir_override
    else:
        with as_file(files("paperlint_engine").joinpath("specs")) as bundled_dir:
            templates = discover_templates(bundled_dir)
        source_label = "the bundled specs"

    if template not in templates:
        available = ", ".join(sorted(templates)) or "(none found)"
        print(
            f"paperlint: unknown template {template!r} (available in {source_label}: {available})",
            file=sys.stderr,
        )
        return None

    return load_spec(templates[template])


def _print_text_report(result: LintResult) -> None:
    print(f"PaperLint report — {result.template_name} ({result.template_id})")
    print(f"file: {result.document.filename}")
    print(
        f"{result.summary.total} issue(s): {result.summary.errors} error(s), "
        f"{result.summary.warnings} warning(s) — "
        f"{result.summary.skipped} rule(s) skipped, "
        f"{result.summary.rule_errors} rule error(s)"
    )
    print()

    if not result.issues:
        print("No issues found.")
    else:
        by_section: dict[str, list] = {}
        for issue in result.issues:
            by_section.setdefault(issue.location.section_path or "(document)", []).append(issue)

        for section, issues in by_section.items():
            print(f"== {section} ==")
            for issue in issues:
                marker = "[ERROR]" if issue.severity is Severity.ERROR else "[WARN] "
                print(f"  {marker} {issue.rule_id}: {issue.message}")
                print(f"          source: {issue.source}")
                print(
                    f"          at: {issue.location.block_id} "
                    f"(paragraph {issue.location.paragraph_index})"
                )
            print()

    if result.rule_errors:
        print("Rule errors (these rules did not complete):")
        for rule_error in result.rule_errors:
            print(f"  ! {rule_error.rule_id}: {rule_error.error}")
        print()


if __name__ == "__main__":
    sys.exit(main())
