import logging

import httpx

from app.config import get_settings
from app.utils.errors import AppError

log = logging.getLogger("rdwsa.storage")
PRIVATE_BUCKET = "profile-photos"


class Storage:
    def _client(self) -> httpx.Client:
        s = get_settings()
        return httpx.Client(base_url=f"{s.supabase_url.rstrip('/')}/storage/v1", timeout=20,
                            headers={"apikey": s.supabase_service_role_key,
                                     "Authorization": f"Bearer {s.supabase_service_role_key}"})

    def upload(self, bucket: str, path: str, data: bytes, content_type: str = "image/webp") -> None:
        try:
            with self._client() as c:
                c.post(f"/object/{bucket}/{path}", content=data,
                       headers={"Content-Type": content_type}).raise_for_status()
        except httpx.HTTPError:
            log.exception("upload to %s failed", bucket)
            raise AppError("The file could not be stored. Try again.", 502, "storage_error")

    def remove(self, bucket: str, path: str) -> None:
        try:
            with self._client() as c:
                c.delete(f"/object/{bucket}/{path}").raise_for_status()
        except httpx.HTTPError:
            log.warning("could not remove old object from %s", bucket)

    def public_url(self, bucket: str, path: str | None) -> str | None:
        return f"{get_settings().supabase_url.rstrip('/')}/storage/v1/object/public/{bucket}/{path}" if path else None

    def signed_urls(self, paths: list[str]) -> dict[str, str]:
        """Short-lived links for private profile photos. Missing images degrade to initials."""
        if not paths:
            return {}
        base = f"{get_settings().supabase_url.rstrip('/')}/storage/v1"
        try:
            with self._client() as c:
                r = c.post(f"/object/sign/{PRIVATE_BUCKET}", json={"expiresIn": 3600, "paths": paths})
                r.raise_for_status()
            return {i["path"]: base + i["signedURL"] for i in r.json() if i.get("signedURL")}
        except (httpx.HTTPError, ValueError, KeyError):
            log.warning("could not sign photo links")
            return {}


storage = Storage()
