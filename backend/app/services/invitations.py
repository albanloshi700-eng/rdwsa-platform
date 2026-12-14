import logging
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_sessionmaker
from app.models import Invitation, InvitationLog, Membership, Profile, Role, UserRole
from app.services import audit, email
from app.utils.errors import AppError, conflict
from app.utils.security import hash_secret, new_code, new_token, normalise_code

log = logging.getLogger("rdwsa.invitations")
INVALID = "This invitation is not valid for that email address. Check both, or ask an administrator for a new one."


def now() -> datetime:
    return datetime.now(timezone.utc)


def state(inv: Invitation) -> str:
    if inv.used_at:
        return "used"
    if inv.revoked_at:
        return "revoked"
    return "expired" if inv.expires_at <= now() else "pending"


def log_event(db: Session, invitation_id, event: str, actor_id=None) -> None:
    db.add(InvitationLog(invitation_id=invitation_id, event=event, actor_id=actor_id))


def generate(db: Session, member: Membership, actor_id, days: int | None = None) -> tuple[Invitation, str, str]:
    """Returns the invitation plus its plaintext token and code, which exist only in this return value."""
    if member.archived_at:
        raise conflict("This member is archived")
    if member.profile_id:
        raise conflict("This member already has an account")
    db.execute(select(Membership.id).where(Membership.id == member.id).with_for_update())
    db.execute(update(Invitation).where(Invitation.membership_id == member.id, Invitation.used_at.is_(None),
               Invitation.revoked_at.is_(None)).values(revoked_at=now(), revoked_by=actor_id))
    token, code = new_token(), new_code()
    inv = Invitation(membership_id=member.id, email=member.email.lower(), token_hash=hash_secret(token),
                     code_hash=hash_secret(code), created_by=actor_id,
                     expires_at=now() + timedelta(days=days or get_settings().invitation_expiry_days))
    db.add(inv)
    db.flush()
    log_event(db, inv.id, "generated", actor_id)
    audit.record(db, actor_id, "invitation.generated", "membership", member.id)
    return inv, token, code


def link_for(token: str) -> str:
    # The token sits in the URL fragment, so it is never sent to web server logs.
    return f"{get_settings().frontend_url.rstrip('/')}/register.html#token={token}"


def deliver(jobs: list[tuple[uuid.UUID, str, str]]) -> None:
    """Background task: (invitation id, token, code). Commits after each message."""
    for invitation_id, token, code in jobs:
        try:
            with get_sessionmaker()() as db:
                inv = db.get(Invitation, invitation_id)
                if not inv or state(inv) != "pending":
                    continue
                member = db.get(Membership, inv.membership_id)
                text = (f"Hello {member.full_name},\n\nYou have been invited to join the RDWSA member portal.\n\n"
                        f"Open this link to set your password:\n{link_for(token)}\n\n"
                        f"Or go to the registration page and enter this code: {code}\n\n"
                        f"This invitation works once, only for {inv.email}, until "
                        f"{inv.expires_at:%d %B %Y %H:%M} UTC.\n")
                result = email.send_and_log(db, inv.email, "invitation", "Your RDWSA invitation", text)
                inv.delivery_status, inv.delivery_error = result.status, result.error
                inv.sent_at = now() if result.status == "sent" else None
                log_event(db, inv.id, f"email_{result.status}")
                db.commit()
        except Exception:
            log.exception("invitation delivery failed for %s", invitation_id)


def find(db: Session, secret: str, address: str) -> Invitation:
    secret = secret.strip()
    column, value = ((Invitation.code_hash, normalise_code(secret)) if len(secret) <= 24
                     else (Invitation.token_hash, secret))
    inv = db.scalar(select(Invitation).where(column == hash_secret(value)))
    if not inv or inv.email != address.strip().lower():
        raise AppError(INVALID, 400, "invalid_invitation")
    current = state(inv)
    if current != "pending":
        messages = {"used": "This invitation has already been used.", "revoked": "This invitation was withdrawn.",
                    "expired": "This invitation has expired."}
        raise AppError(messages[current], 410, f"invitation_{current}")
    member = db.get(Membership, inv.membership_id)
    if member.profile_id or member.archived_at or member.email.lower() != inv.email:
        raise AppError(INVALID, 400, "invalid_invitation")
    return inv


def redeem(db: Session, provider, secret: str, address: str, password: str) -> None:
    """Consume the invitation and create the account as one unit.

    The conditional UPDATE takes a row lock: a second request for the same invitation waits,
    then matches no row. If account creation fails, the rollback leaves the invitation unused.
    """
    if not email.is_configured():
        raise AppError("Registration is unavailable because email verification is not set up yet.",
                       503, "email_not_configured")
    inv = find(db, secret, address)
    claimed = db.execute(update(Invitation).where(
        Invitation.id == inv.id, Invitation.use_count == 0, Invitation.used_at.is_(None),
        Invitation.revoked_at.is_(None), Invitation.expires_at > func.now())
        .values(use_count=1, used_at=func.now()).returning(Invitation.id)).scalar()
    if not claimed:
        db.rollback()
        raise AppError("This invitation has already been used.", 410, "invitation_used")
    member = db.scalar(select(Membership).where(Membership.id == inv.membership_id).with_for_update())
    if member.profile_id:
        db.rollback()
        raise conflict("This member already has an account")
    redirect = f"{get_settings().frontend_url.rstrip('/')}/login.html?verified=1"
    user_id = None
    try:
        user_id, verify_link = provider.create_unverified_user(inv.email, password, redirect)
        db.add(Profile(id=user_id, email=inv.email, full_name=member.full_name))
        db.flush()
        role_id = db.scalar(select(Role.id).where(Role.name == "member"))
        db.add(UserRole(user_id=user_id, role_id=role_id))
        member.profile_id = user_id
        db.execute(update(Invitation).where(Invitation.id == inv.id).values(used_by=user_id))
        log_event(db, inv.id, "redeemed", user_id)
        audit.record(db, user_id, "account.registered", "membership", member.id)
        result = email.send_and_log(db, inv.email, "verification", "Confirm your email for RDWSA",
                                    f"Confirm your email address to finish registration:\n{verify_link}\n")
        if result.status == "failed":
            raise AppError("We could not send the verification email, so no account was created. Try again shortly.",
                           502, "email_failed")
        db.commit()
    except Exception as exc:
        db.rollback()
        if user_id:
            try:
                provider.delete_user(user_id)
            except Exception:
                log.error("orphaned auth user %s must be deleted manually", user_id)
        if isinstance(exc, IntegrityError):
            raise conflict("An account already exists for this email")
        raise


def list_stmt(status: str | None, q: str | None):
    stmt = select(Invitation, Membership.full_name, Membership.member_code).join(
        Membership, Membership.id == Invitation.membership_id).order_by(Invitation.created_at.desc())
    open_ = (Invitation.used_at.is_(None), Invitation.revoked_at.is_(None))
    if status == "used":
        stmt = stmt.where(Invitation.used_at.isnot(None))
    elif status == "revoked":
        stmt = stmt.where(Invitation.revoked_at.isnot(None), Invitation.used_at.is_(None))
    elif status == "expired":
        stmt = stmt.where(*open_, Invitation.expires_at <= func.now())
    elif status == "pending":
        stmt = stmt.where(*open_, Invitation.expires_at > func.now())
    elif status == "failed":
        stmt = stmt.where(*open_, Invitation.delivery_status == "failed")
    if q:
        from app.utils.query import like
        stmt = stmt.where(or_(like(Membership.full_name, q), like(Invitation.email, q)))
    return stmt
