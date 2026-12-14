import uuid
from dataclasses import dataclass, field
from functools import lru_cache

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Membership, Permission, Profile, Role, RolePermission, UserRole
from app.utils.errors import AppError, forbidden

bearer = HTTPBearer(auto_error=False)


@lru_cache
def _jwks(url: str):
    return jwt.PyJWKClient(url, cache_keys=True, lifespan=600, timeout=10)


def decode_token(token: str) -> dict:
    s = get_settings()
    issuer = f"{s.supabase_url.rstrip('/')}/auth/v1"
    try:
        alg = jwt.get_unverified_header(token).get("alg")
        if alg == "HS256" and s.supabase_jwt_secret:
            key = s.supabase_jwt_secret
        elif alg in ("RS256", "ES256"):
            key = _jwks(f"{issuer}/.well-known/jwks.json").get_signing_key_from_jwt(token).key
        else:
            raise jwt.InvalidAlgorithmError("unsupported algorithm")
        return jwt.decode(token, key, algorithms=[alg], audience="authenticated", issuer=issuer,
                          options={"require": ["exp", "sub", "aud", "iss"]}, leeway=10)
    except jwt.ExpiredSignatureError:
        raise AppError("Your session has expired. Sign in again.", 401, "token_expired")
    except jwt.PyJWTError:
        raise AppError("Sign in to continue", 401, "invalid_token")


@dataclass
class CurrentUser:
    profile: Profile
    membership: Membership | None
    roles: set[str] = field(default_factory=set)
    permissions: set[str] = field(default_factory=set)
    aal: str = "aal1"

    @property
    def id(self) -> uuid.UUID:
        return self.profile.id

    @property
    def is_active_member(self) -> bool:
        m = self.membership
        return bool(m and m.status == "active" and not m.archived_at)

    @property
    def is_admin(self) -> bool:
        return bool(self.roles - {"member"})


def optional_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                  db: Session = Depends(get_db)) -> CurrentUser | None:
    if credentials is None:
        return None
    claims = decode_token(credentials.credentials)
    try:
        user_id = uuid.UUID(claims["sub"])
    except ValueError:
        raise AppError("Sign in to continue", 401, "invalid_token")
    profile = db.get(Profile, user_id)
    if profile is None:
        raise AppError("This account is not registered with RDWSA", 401, "unknown_account")
    if profile.account_status != "active":
        raise AppError("This account has been disabled", 403, "account_disabled")
    rows = db.execute(select(Role.name, Permission.code).select_from(UserRole)
                      .join(Role, Role.id == UserRole.role_id)
                      .outerjoin(RolePermission, RolePermission.role_id == Role.id)
                      .outerjoin(Permission, Permission.id == RolePermission.permission_id)
                      .where(UserRole.user_id == user_id)).all()
    membership = db.scalar(select(Membership).where(Membership.profile_id == user_id))
    return CurrentUser(profile, membership, {r for r, _ in rows}, {p for _, p in rows if p},
                       claims.get("aal", "aal1"))


def current_user(user: CurrentUser | None = Depends(optional_user)) -> CurrentUser:
    if user is None:
        raise AppError("Sign in to continue", 401, "not_authenticated")
    return user


def check_mfa(user: CurrentUser) -> None:
    if get_settings().require_admin_mfa and user.aal != "aal2":
        raise AppError("Administrators must sign in with two-step verification", 403, "mfa_required")


def require(permission: str):
    def dependency(user: CurrentUser = Depends(current_user)) -> CurrentUser:
        if permission not in user.permissions:
            raise forbidden()
        check_mfa(user)
        return user
    return dependency


def require_admin(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    if not user.is_admin:
        raise forbidden()
    check_mfa(user)
    return user


def require_member(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    if user.membership is None:
        raise forbidden("Your account is not linked to a membership record")
    return user


def require_active_member(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    if not (user.is_active_member or "members.read" in user.permissions):
        raise forbidden("This is available to active members")
    return user
