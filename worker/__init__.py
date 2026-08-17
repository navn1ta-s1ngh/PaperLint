"""Celery worker: fetches uploaded files, invokes the engine, persists results.

Thin by design (spec §12) -- contains no linting logic of its own.
"""
