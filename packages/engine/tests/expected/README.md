# Expected (golden-file) issue output

One JSON file per `*-invalid` fixture in `../fixtures/`, e.g.
`ieee-invalid.json`, recording the exact issues `lint_document` should
produce for that fixture: same rule IDs, same severities, same block
IDs, same order (spec §13.2).

None exist yet — they're written alongside their fixture and the
parser/checks that make them pass, in Phase 1/2. A change in this file
should always appear in the same commit as the engine change that
caused it, so the diff is a reviewable, intentional decision rather than
a silent behavior change.
