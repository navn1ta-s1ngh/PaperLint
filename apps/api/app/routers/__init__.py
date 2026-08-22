"""API routers: auth, projects, versions (upload + analyze), reports
(spec §12).

Request/response wiring only -- never linting logic (spec §6.3). Every
route persists or serves data; the engine (``packages/engine``) is the
only thing that ever computes a lint finding.
"""
