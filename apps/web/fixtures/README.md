# Fixtures

Static engine output, committed so the standalone viewer (Phase 2.5) has
zero runtime dependency on a backend or on running the CLI yourself.
Never hand-edited — regenerate with the real CLI from the repo root
(`.venv` active, `paperlint-engine` installed):

```bash
paperlint packages/engine/tests/fixtures/ieee-invalid.docx --template ieee --output json > apps/web/fixtures/sample-report.json
paperlint packages/engine/tests/fixtures/ieee-invalid.docx --template ieee --output html > apps/web/fixtures/sample-document.html

paperlint packages/engine/tests/fixtures/ieee-valid.docx --template ieee --output json > apps/web/fixtures/sample-report-valid.json
paperlint packages/engine/tests/fixtures/ieee-valid.docx --template ieee --output html > apps/web/fixtures/sample-document-valid.html
```

Note: the CLI exits non-zero when it finds issues (exit code 1 for
`ieee-invalid.docx` — "lint issues found", per the documented exit-code
precedence in ARCHITECTURE.md) — that's expected, not a generation
failure. `ieee-valid.docx` exits 0 (zero issues).

- `sample-report.json` / `sample-document.html` — `ieee-invalid.docx`,
  23 issues, byte-identical to
  `packages/engine/tests/expected/ieee-invalid.json` /
  `ieee-invalid.html` (verified at generation time).
- `sample-report-valid.json` / `sample-document-valid.html` —
  `ieee-valid.docx`, zero issues, one skipped rule
  (`IEEE-ABS-002` / `llm_not_implemented`) — the empty-state fixture.

Loaded exclusively through `apps/web/lib/report/data-source.ts`
(`loadReport` / `loadDocumentHtml`) — no component reads these files
directly.
