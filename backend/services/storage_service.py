"""
Storage Service — MinIO integration for file upload/download.
"""
from __future__ import annotations

import io
import os
import uuid
from pathlib import Path

from config import settings

try:
    from minio import Minio
    from minio.error import S3Error
    MINIO_AVAILABLE = True
except ImportError:
    MINIO_AVAILABLE = False


def _get_client() -> "Minio":
    return Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )


def ensure_bucket() -> None:
    """Create the documents bucket if it doesn't exist."""
    if not MINIO_AVAILABLE:
        return
    client = _get_client()
    if not client.bucket_exists(settings.minio_bucket):
        client.make_bucket(settings.minio_bucket)


def upload_file(local_path: str, object_name: str | None = None) -> str:
    """
    Upload a local file to MinIO. Returns the object URL.
    Falls back to returning the local path if MinIO is unavailable.
    """
    if not MINIO_AVAILABLE:
        return local_path

    if object_name is None:
        object_name = f"{uuid.uuid4()}/{Path(local_path).name}"

    try:
        ensure_bucket()
        client = _get_client()
        client.fput_object(settings.minio_bucket, object_name, local_path)
        url = f"http://{settings.minio_endpoint}/{settings.minio_bucket}/{object_name}"
        return url
    except Exception as exc:
        print(f"[Storage] Upload failed: {exc}")
        return local_path


def download_file(object_name: str, local_path: str) -> str:
    """Download a file from MinIO to a local path."""
    if not MINIO_AVAILABLE:
        return local_path
    try:
        client = _get_client()
        client.fget_object(settings.minio_bucket, object_name, local_path)
        return local_path
    except Exception as exc:
        print(f"[Storage] Download failed: {exc}")
        return local_path
