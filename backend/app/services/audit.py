from sqlalchemy.orm import Session

from app.models import AuditLog

FORBIDDEN_KEYS = ("password", "token", "secret", "code", "key", "link")


def record(db: Session, actor_id, action: str, target_type: str, target_id=None, **meta) -> None:
    clean = {k: v for k, v in meta.items() if not any(f in k.lower() for f in FORBIDDEN_KEYS)}
    db.add(AuditLog(actor_id=actor_id, action=action, target_type=target_type,
                    target_id=str(target_id) if target_id else None, meta=clean))
