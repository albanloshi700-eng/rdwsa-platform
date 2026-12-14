from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies.auth import CurrentUser, current_user
from app.schemas.invitations import Check, Register
from app.services import invitations, members
from app.services.auth_provider import get_auth_provider
from app.utils.ratelimit import limit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/config")
def config():
    """Public values the browser needs to talk to Supabase Auth. The anon key is designed to be public."""
    s = get_settings()
    return {"supabase_url": s.supabase_url.rstrip("/"), "supabase_anon_key": s.supabase_anon_key,
            "require_admin_mfa": s.require_admin_mfa}


@router.get("/me")
def me(user: CurrentUser = Depends(current_user)):
    m = user.membership
    return {"id": str(user.id), "email": user.profile.email, "full_name": m.full_name if m else user.profile.full_name,
            "roles": sorted(user.roles), "permissions": sorted(user.permissions), "is_admin": user.is_admin,
            "membership": None if not m else {"id": str(m.id), "member_code": m.member_code,
                                              "category": m.category, "status": m.status}}


@router.post("/invitations/check", dependencies=[Depends(limit("invite-check", 10, 600))])
def check(body: Check, db: Session = Depends(get_db)):
    inv = invitations.find(db, body.secret, body.email)
    return {"full_name": members.get(db, inv.membership_id).full_name, "email": inv.email,
            "expires_at": inv.expires_at}


@router.post("/register", status_code=201, dependencies=[Depends(limit("register", 8, 600))])
def register(body: Register, db: Session = Depends(get_db), provider=Depends(get_auth_provider)):
    invitations.redeem(db, provider, body.secret, body.email, body.password)
    return {"message": "Account created. Check your email and confirm your address before signing in."}
