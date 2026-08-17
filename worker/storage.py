"""Worker-side object storage client -- fetch only, mirrors
``apps.api.app.services.storage`` in shape but is its own implementation.

Kept separate rather than imported from ``apps/api``: the worker must
not depend on the API package (spec §6.3), since the API owns auth and
persistence internals the worker has no business importing. Both sides
independently speak the same S3-compatible API (spec §16.2).
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class DownloadableStorage(Protocol):
    def download_to(self, key: str, destination: Path) -> Path: ...


class S3DownloadClient:
    """Not implemented yet -- Phase 5 (spec §15)."""

    def __init__(
        self, *, endpoint_url: str, bucket: str, access_key: str, secret_key: str, region: str
    ):
        self.endpoint_url = endpoint_url
        self.bucket = bucket
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region

    def download_to(self, key: str, destination: Path) -> Path:
        raise NotImplementedError("worker file fetch is Phase 5 work — see spec §15")
