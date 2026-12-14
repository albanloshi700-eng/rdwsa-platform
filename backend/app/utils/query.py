from sqlalchemy import func, select
from sqlalchemy.orm import Session


def like(column, term: str):
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return column.ilike(f"%{escaped}%", escape="\\")


def paginate(db: Session, stmt, page: int, size: int) -> dict:
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.limit(size).offset((page - 1) * size)).all()
    return {"items": [r[0] if len(r) == 1 else r for r in rows], "total": total, "page": page,
            "size": size, "pages": max(1, -(-total // size))}


def safe_cell(value):
    """Stop spreadsheet formula injection in exported files."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value
