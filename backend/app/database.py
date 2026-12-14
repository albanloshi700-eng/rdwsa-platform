from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


@lru_cache
def get_engine():
    # prepare_threshold=None keeps psycopg compatible with Supabase's poolers.
    return create_engine(get_settings().sqlalchemy_url, pool_pre_ping=True, pool_size=5,
                         max_overflow=5, connect_args={"prepare_threshold": None})


@lru_cache
def get_sessionmaker():
    return sessionmaker(get_engine(), expire_on_commit=False)


def get_db():
    session: Session = get_sessionmaker()()
    try:
        yield session
    finally:
        session.close()
