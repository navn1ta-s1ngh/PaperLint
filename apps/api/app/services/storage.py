"""Object storage boundary (spec §11, §16).

MinIO locally, an S3-compatible provider when deployed -- same API, so
swapping providers is configuration only (spec §16.2). The full upload
flow (presigned PUT, completion callback) is Phase 4 work; this fixes
the interface the router and worker will both need.

This client is deliberately not shared with ``worker/`` -- the worker
must not depend on ``apps/api`` (spec §6.3, "worker ... must not
reimplement or override engine decisions", and more generally the API
owns persistence while the worker stays a thin engine wrapper). Each
side gets its own minimal client against the same S3-compatible API.
"""

from __future__ import annotations

from typing import Protocol


class StorageClient(Protocol):
    def presigned_upload_url(self, key: str, *, expires_in: int = 3600) -> str: ...

    def presigned_download_url(self, key: str, *, expires_in: int = 3600) -> str: ...


class S3StorageClient:
    """Boto3-backed implementation, works against MinIO and real S3 alike.

    Not implemented yet -- Phase 4 (spec §15).
    """

    def __init__(
        self, *, endpoint_url: str, bucket: str, access_key: str, secret_key: str, region: str
    ):
        self.endpoint_url = endpoint_url
        self.bucket = bucket
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region

    def presigned_upload_url(self, key: str, *, expires_in: int = 3600) -> str:
        raise NotImplementedError("presigned uploads are Phase 4 work — see spec §15")

    def presigned_download_url(self, key: str, *, expires_in: int = 3600) -> str:
        raise NotImplementedError("presigned downloads are Phase 4 work — see spec §15")
