"""Private object storage. Keys are opaque (`users/<uid>/<uuid>.pdf`); user-supplied filenames are
never used in paths. Nothing is ever served from a public URL."""
from __future__ import annotations

import os
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

import httpx

from app.core.config import get_settings


class Storage(ABC):
    @abstractmethod
    def put(self, key: str, data: bytes, content_type: str = "application/pdf") -> None: ...
    @abstractmethod
    def get(self, key: str) -> bytes: ...
    @abstractmethod
    def delete(self, key: str) -> None: ...
    @abstractmethod
    def signed_url(self, key: str, filename: str) -> str | None:
        """Short-lived URL, or None if the backend streams through the API instead."""


def new_key(user_id: uuid.UUID, kind: str, ext: str = "pdf") -> str:
    assert kind in {"originals", "generated"}
    return f"users/{user_id}/{kind}/{uuid.uuid4().hex}.{ext}"


class LocalStorage(Storage):
    """Development only (refused in production by config). Files live outside any web root and are
    streamed by the API after an ownership check."""

    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        p = (self.root / key).resolve()
        if self.root not in p.parents:
            raise ValueError("invalid storage key")
        return p

    def put(self, key: str, data: bytes, content_type: str = "application/pdf") -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, p)

    def get(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def signed_url(self, key: str, filename: str) -> str | None:
        return None


class SupabaseStorage(Storage):
    def __init__(self) -> None:
        s = get_settings()
        self.base = s.supabase_url.rstrip("/") + "/storage/v1"
        self.bucket = s.supabase_storage_bucket
        self.headers = {"authorization": f"Bearer {s.supabase_service_role_key.get_secret_value()}",
                        "apikey": s.supabase_service_role_key.get_secret_value()}
        self.ttl = s.signed_url_ttl_seconds

    def put(self, key: str, data: bytes, content_type: str = "application/pdf") -> None:
        r = httpx.post(f"{self.base}/object/{self.bucket}/{key}", content=data, timeout=60,
                       headers={**self.headers, "content-type": content_type, "x-upsert": "false"})
        r.raise_for_status()

    def get(self, key: str) -> bytes:
        r = httpx.get(f"{self.base}/object/authenticated/{self.bucket}/{key}", headers=self.headers, timeout=60)
        r.raise_for_status()
        return r.content

    def delete(self, key: str) -> None:
        httpx.request("DELETE", f"{self.base}/object/{self.bucket}", headers=self.headers,
                      json={"prefixes": [key]}, timeout=30).raise_for_status()

    def signed_url(self, key: str, filename: str) -> str | None:
        r = httpx.post(f"{self.base}/object/sign/{self.bucket}/{key}", headers=self.headers,
                       json={"expiresIn": self.ttl}, timeout=15)
        r.raise_for_status()
        signed = r.json()["signedURL"]
        return f"{get_settings().supabase_url.rstrip('/')}/storage/v1{signed}&download={filename}"


_storage: Storage | None = None


def get_storage() -> Storage:
    global _storage
    if _storage is None:
        s = get_settings()
        _storage = SupabaseStorage() if s.storage_backend == "supabase" else LocalStorage(s.local_storage_root)
    return _storage


def set_storage(storage: Storage | None) -> None:
    global _storage
    _storage = storage
