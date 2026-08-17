# Integration tests

Cross-service tests that exercise the API against a real (test)
database and, for the "9 resolved, 1 new" comparison flow (spec §9.4),
a real report/issue history -- not unit tests for a single layer.

Real work starts in Phase 4/5 once auth, persistence, and job dispatch
exist (spec §15). `test_health.py` is the one thing this scaffold phase
can actually check end-to-end: that the API container/process comes up
and answers.
