"""Server-side calls to Supabase Auth (GoTrue) using the service key."""
import uuid

import httpx

from app.config import get_settings
from app.utils.errors import AppError, conflict


class SupabaseAuthProvider:
    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.transport = transport

    def _client(self) -> httpx.Client:
        s = get_settings()
        return httpx.Client(base_url=f"{s.supabase_url.rstrip('/')}/auth/v1", timeout=15, transport=self.transport,
                            headers={"apikey": s.supabase_service_role_key,
                                     "Authorization": f"Bearer {s.supabase_service_role_key}"})

    def create_unverified_user(self, email: str, password: str, redirect_to: str) -> tuple[uuid.UUID, str]:
        """Creates the account and returns (user id, email verification link). Sends no email itself."""
        try:
            with self._client() as c:
                r = c.post("/admin/generate_link", json={"type": "signup", "email": email, "password": password,
                                                         "redirect_to": redirect_to})
        except httpx.HTTPError:
            raise AppError("The sign-in service is unreachable. Try again shortly.", 503, "auth_unavailable")
        if r.status_code >= 400:
            body = r.text.lower()
            if "already" in body or "exists" in body:
                raise conflict("An account already exists for this email")
            if "password" in body:
                raise AppError("The password was rejected. Choose a stronger one.", 422, "weak_password")
            raise AppError("The account could not be created", 502, "auth_error")
        data = r.json()
        user = data.get("user") or data
        link = data.get("action_link") or (data.get("properties") or {}).get("action_link")
        if not link or not user.get("id"):
            raise AppError("The sign-in service returned an unexpected response", 502, "auth_error")
        return uuid.UUID(user["id"]), link

    def delete_user(self, user_id: uuid.UUID) -> None:
        with self._client() as c:
            c.delete(f"/admin/users/{user_id}").raise_for_status()

    def get_user(self, user_id: uuid.UUID) -> dict | None:
        with self._client() as c:
            r = c.get(f"/admin/users/{user_id}")
        return r.json() if r.status_code == 200 else None


def get_auth_provider() -> SupabaseAuthProvider:
    return SupabaseAuthProvider()
