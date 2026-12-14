"""DEMO DATA for local development only. Every name is clearly marked "Demo"."""
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, text

from app.config import get_settings
from app.database import get_sessionmaker
from app.models import (Committee, CommitteeMember, Event, Membership, News, Profile, Role, UserRole)
from app.services import members
from devtools.mock_supabase import password_hash

PASSWORD = "demo-password-123"
PEOPLE = [  # name, category, university, department, batch, grad year, profession, organisation
    ("Demo Ayesha Rahman", "alumni", "Demo University of Rangpur", "Computer Science", "2014", 2018, "Software engineer", "Demo Softworks"),
    ("Demo Kamrul Hasan", "alumni", "Demo National University", "Economics", "2012", 2016, "Banker", "Demo Bank"),
    ("Demo Nusrat Jahan", "alumni", "Demo Medical College", "Medicine", "2011", 2017, "Doctor", "Demo Hospital"),
    ("Demo Tanvir Ahmed", "alumni", "Demo Engineering University", "Civil Engineering", "2015", 2019, "Site engineer", "Demo Builders"),
    ("Demo Farzana Akter", "student", "Demo University of Rangpur", "English", "2023", None, None, None),
    ("Demo Sabbir Hossain", "student", "Demo Engineering University", "Electrical Engineering", "2024", None, None, None),
]


def account(db, address: str, name: str, role: str) -> uuid.UUID:
    uid = db.execute(text("INSERT INTO auth.users(email, encrypted_password, email_confirmed_at) "
                          "VALUES (:e, :p, now()) RETURNING id"), {"e": address, "p": password_hash(PASSWORD)}).scalar()
    db.add(Profile(id=uid, email=address, full_name=name))
    db.flush()
    for r in {"member", role}:
        db.add(UserRole(user_id=uid, role_id=db.scalar(select(Role.id).where(Role.name == r))))
    return uid


def seed() -> None:
    if get_settings().is_production:
        raise SystemExit("Demo data must never be loaded in production.")
    with get_sessionmaker()() as db:
        if db.scalar(select(Membership.id).limit(1)):
            return
        admin = account(db, "admin@example.com", "Demo Administrator", "super_admin")
        created = []
        for i, (name, category, university, department, batch, year, profession, org) in enumerate(PEOPLE):
            m = members.create(db, {"full_name": name, "email": f"member{i + 1}@example.com", "category": category,
                                    "status": "active", "university": university, "department": department,
                                    "batch": batch, "graduation_year": year, "profession": profession,
                                    "organization": org, "district": "Rangpur", "phone": f"0170000000{i}"}, admin)
            m.organization_visibility = "public"
            created.append(m)
        first = created[0]
        first.profile_id = account(db, first.email, first.full_name, "member")
        db.add(News(title="Demo: Winter clothing drive opens", published=True,
                    published_at=datetime.now(timezone.utc), body="This is demo text. Members are collecting warm "
                    "clothes for families in the northern districts. Replace it from the administration pages."))
        db.add(News(title="Demo: Mentoring for first-year students", published=True,
                    published_at=datetime.now(timezone.utc) - timedelta(days=12),
                    body="This is demo text. Alumni volunteers are pairing up with new students this term."))
        for days, title, place in ((19, "Demo: Annual reunion", "Demo Hall, Dhaka"),
                                   (47, "Demo: Career guidance session", "Demo Auditorium, Rangpur")):
            db.add(Event(title=title, description="Demo event description.", location=place, published=True,
                         published_at=datetime.now(timezone.utc),
                         starts_at=datetime.now(timezone.utc) + timedelta(days=days)))
        committee = Committee(name="Executive Committee", term="Demo term", is_current=True)
        db.add(committee)
        db.flush()
        for order, (m, post) in enumerate(zip(created, ["President", "General Secretary", "Treasurer"])):
            db.add(CommitteeMember(committee_id=committee.id, membership_id=m.id, name=m.full_name,
                                   designation=post, sort_order=order))
        db.commit()
