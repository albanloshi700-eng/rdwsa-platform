"""Accounts and role assignment."""
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import CurrentUser, require
from app.models import Membership, Profile, Role, UserRole
from app.schemas.content import AccountStatus, RoleChange
from app.services import audit
from app.services.auth_provider import get_auth_provider
from app.utils.errors import AppError, conflict, forbidden, not_found
from app.utils.query import like, paginate

router = APIRouter(prefix="/roles", tags=["roles and accounts"])


def roles_of(db: Session, user_id) -> set[str]:
    return set(db.scalars(select(Role.name).join(UserRole, UserRole.role_id == Role.id)
                          .where(UserRole.user_id == user_id)))


def lock_super_admins(db: Session) -> list:
    """Serialises changes to super admins so two requests cannot remove the last two at once."""
    db.execute(select(Role.id).where(Role.name == "super_admin").with_for_update())
    return db.scalars(select(UserRole.user_id).join(Role).join(Profile, Profile.id == UserRole.user_id)
                      .where(Role.name == "super_admin", Profile.account_status == "active")).all()


@router.get("")
def list_roles(db: Session = Depends(get_db), user: CurrentUser = Depends(require("users.manage"))):
    return [{"name": r.name, "description": r.description,
             "users": db.scalar(select(func.count()).select_from(UserRole).where(UserRole.role_id == r.id))}
            for r in db.scalars(select(Role).order_by(Role.id))]


@router.get("/users")
def users(q: str | None = None, admins_only: bool = False, page: int = Query(1, ge=1),
          size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db),
          user: CurrentUser = Depends(require("users.manage"))):
    stmt = select(Profile, Membership.status, Membership.member_code).outerjoin(
        Membership, Membership.profile_id == Profile.id).order_by(func.lower(Profile.full_name), Profile.id)
    if q:
        stmt = stmt.where(or_(like(Profile.full_name, q), like(Profile.email, q)))
    if admins_only:
        stmt = stmt.where(Profile.id.in_(select(UserRole.user_id).join(Role).where(Role.name != "member")))
    result = paginate(db, stmt, page, size)
    result["items"] = [{"id": p.id, "full_name": p.full_name, "email": p.email, "account_status": p.account_status,
                        "created_at": p.created_at, "membership_status": status, "member_code": code,
                        "roles": sorted(roles_of(db, p.id))} for p, status, code in result["items"]]
    return result


@router.get("/users/{user_id}/verification")
def verification(user_id: uuid.UUID, user: CurrentUser = Depends(require("users.manage")),
                 provider=Depends(get_auth_provider)):
    info = provider.get_user(user_id)
    if info is None:
        raise not_found("Account")
    return {"email_confirmed": bool(info.get("email_confirmed_at")), "last_sign_in_at": info.get("last_sign_in_at")}


@router.put("/users/{user_id}/status")
def set_status(user_id: uuid.UUID, body: AccountStatus, db: Session = Depends(get_db),
               user: CurrentUser = Depends(require("users.manage"))):
    target = db.get(Profile, user_id)
    if not target:
        raise not_found("Account")
    if target.id == user.id:
        raise forbidden("You cannot disable or reactivate your own account")
    supers = lock_super_admins(db)
    if roles_of(db, user_id) - {"member"} and "roles.manage" not in user.permissions:
        raise forbidden("Only a super admin can change an administrator's account")
    if body.account_status == "disabled" and supers == [user_id]:
        raise conflict("The last super admin cannot be disabled")
    target.account_status = body.account_status
    audit.record(db, user.id, "account." + ("disabled" if body.account_status == "disabled" else "reactivated"),
                 "profile", user_id)
    db.commit()
    return {"message": "Account updated"}


def _role(db: Session, name: str) -> Role:
    role = db.scalar(select(Role).where(Role.name == name))
    if not role:
        raise not_found("Role")
    if name == "member":
        raise AppError("The member role is assigned automatically")
    return role


@router.post("/users/{user_id}/grant")
def grant(user_id: uuid.UUID, body: RoleChange, db: Session = Depends(get_db),
          user: CurrentUser = Depends(require("roles.manage"))):
    if user_id == user.id:
        raise forbidden("You cannot change your own roles")
    target = db.get(Profile, user_id)
    if not target:
        raise not_found("Account")
    role = _role(db, body.role)
    if not db.get(UserRole, (user_id, role.id)):
        db.add(UserRole(user_id=user_id, role_id=role.id, granted_by=user.id))
        audit.record(db, user.id, "role.granted", "profile", user_id, role=role.name)
        db.commit()
    return {"message": "Role granted"}


@router.post("/users/{user_id}/revoke")
def revoke(user_id: uuid.UUID, body: RoleChange, db: Session = Depends(get_db),
           user: CurrentUser = Depends(require("roles.manage"))):
    if user_id == user.id:
        raise forbidden("You cannot change your own roles")
    role = _role(db, body.role)
    supers = lock_super_admins(db)
    if role.name == "super_admin" and supers == [user_id]:
        raise conflict("The last super admin cannot be removed")
    link = db.get(UserRole, (user_id, role.id))
    if link:
        db.delete(link)
        audit.record(db, user.id, "role.revoked", "profile", user_id, role=role.name)
        db.commit()
    return {"message": "Role removed"}
