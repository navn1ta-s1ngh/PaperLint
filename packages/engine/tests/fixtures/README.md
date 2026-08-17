# Fixtures

Deliberately constructed `.docx` files with known, documented violations
(spec §13.1). None exist yet — this is Phase 1 work; authoring them is
part of proving the parser, not a preliminary to it.

Intended fixtures:

| File | Purpose |
|---|---|
| `ieee-valid.docx` | Conforms to the IEEE Conference template. Must produce **zero** issues against `specs/ieee-conference.yaml`. Any issue raised here is a false positive and a bug. |
| `ieee-invalid.docx` | Contains a known, documented set of IEEE violations (see below). |
| `elsevier-valid.docx` | Conforms to the Elsevier generic template. Must produce zero issues against `specs/elsevier-generic.yaml`. |
| `elsevier-invalid.docx` | Contains a known, documented set of Elsevier violations. |

## Planned violations for the `*-invalid` fixtures

Per spec §13.1, each `*-invalid` fixture should contain, at minimum:

- Abstract outside the allowed word range
- Missing conclusion section
- Figure caption on the wrong side of its figure
- A reference present in the list but never cited in the text
- Incorrect citation style for the template (numbered vs. author-year)
- A missing required heading
- Formatting violations — wrong font family, size, or spacing

When these fixtures are authored (Phase 1), add a note here recording
**exactly** which violations each one contains and why, so a future
contributor can tell an intentional defect from an accidental one (spec
§13.1). Each `*-invalid` fixture also needs a matching golden file under
`../expected/` (spec §13.2).

**Do not fake this.** Tests must exercise the real parser against real
`.docx` files — mocking parser output to make a rule test pass proves
nothing about whether the parser can extract that structure from an
actual document, which is precisely where the risk lives (spec §13.3).
