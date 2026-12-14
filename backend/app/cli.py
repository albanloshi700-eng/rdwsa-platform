"""Run from backend/:  python -m app.cli create-super-admin --email you@example.com --name "Your Name" """
import argparse
import uuid

from sqlalchemy import select, text

from app.database import get_sessionmaker
from app.models import Profile, Role, UserRole
from app.services import audit


def create_super_admin(address: str, name: str) -> None:
    with get_sessionmaker()() as db:
        user_id = db.execute(text("SELECT id FROM auth.users WHERE lower(email) = lower(:e)"), {"e": address}).scalar()
        if not user_id:
            raise SystemExit("No auth user with that email. Create it first in Supabase > Authentication > Users.")
        user_id = uuid.UUID(str(user_id))
        if not db.get(Profile, user_id):
            db.add(Profile(id=user_id, email=address.lower(), full_name=name))
            db.flush()
        role_id = db.scalar(select(Role.id).where(Role.name == "super_admin"))
        if not db.get(UserRole, (user_id, role_id)):
            db.add(UserRole(user_id=user_id, role_id=role_id))
            audit.record(db, None, "role.granted", "profile", user_id, role="super_admin", via="cli")
        db.commit()
    print(f"{address} is now a super admin.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    admin = sub.add_parser("create-super-admin")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name", required=True)
    args = parser.parse_args()
    create_super_admin(args.email, args.name)


if __name__ == "__main__":
    main()
