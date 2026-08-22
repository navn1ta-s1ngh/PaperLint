"""Object storage boundary (spec §11, §16).

MinIO locally, an S3-compatible provider when deployed -- same API, so
swapping providers is configuration only (spec §16.2). Files never pass
through the API process: ``POST /projects/{id}/versions`` hands the
client a presigned PUT URL and the client uploads directly to storage;
``POST /versions/{id}/analyze`` downloads server-side (a normal,
credentialed ``get_object`` -- the server already holds the credentials,
so there's no reason to sign a URL to itself just to read it back).

This client is deliberately not shared with ``worker/`` -- the worker
must not depend on ``apps/api`` (spec §6.3, "worker ... must not
reimplement or override engine decisions", and more generally the API
owns persistence while the worker stays a thin engine wrapper). Each
side gets its own minimal client against the same S3-compatible API.
"""

from __future__ import annotations

from typing import Protocol

import boto3
from botocore.client import Config as BotoConfig
from botocore.exceptions import ClientError

from app.core.config import get_settings


class StorageClient(Protocol):
    def ensure_bucket(self) -> None: ...

    def presigned_upload_url(
        self, key: str, *, content_type: str, expires_in: int = 3600
    ) -> str: ...

    def download_bytes(self, key: str) -> bytes: ...


class S3StorageClient:
    """Boto3-backed implementation, works against MinIO and real S3 alike."""

    def __init__(
        self,
        *,
        endpoint_url: str | None,
        bucket: str,
        access_key: str,
        secret_key: str,
        region: str,
    ):
        self.bucket = bucket
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            # Path-style addressing + SigV4: what MinIO expects; real S3
            # accepts both, so this is safe for both targets (spec §16.2).
            config=BotoConfig(signature_version="s3v4", s3={"addressing_style": "path"}),
        )

    def ensure_bucket(self) -> None:
        try:
            self._client.head_bucket(Bucket=self.bucket)
        except ClientError:
            self._client.create_bucket(Bucket=self.bucket)

    def presigned_upload_url(self, key: str, *, content_type: str, expires_in: int = 3600) -> str:
        return self._client.generate_presigned_url(
            "put_object",
            Params={"Bucket": self.bucket, "Key": key, "ContentType": content_type},
            ExpiresIn=expires_in,
        )

    def download_bytes(self, key: str) -> bytes:
        obj = self._client.get_object(Bucket=self.bucket, Key=key)
        return obj["Body"].read()


def get_storage_client() -> StorageClient:
    """A FastAPI dependency factory, not ``@lru_cache``d: tests run against
    an in-process mock S3 (moto) that must intercept calls made *during*
    its active context, and boto3 client construction is cheap enough that
    caching buys nothing worth the test friction.
    """

    settings = get_settings()
    return S3StorageClient(
        endpoint_url=settings.s3_endpoint_url,
        bucket=settings.s3_bucket,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        region=settings.s3_region,
    )
