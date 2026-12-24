"""Database session and engine.

SQLite is the persistence layer: file-based, zero external services, works
offline, and is sufficient for the competition scope. Every table enforces
user/workspace ownership at the schema level (foreign keys); authorization is
checked again in the API layer (defense in depth).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from proofgrid.core.config import config


class Base(DeclarativeBase):
    pass


_engine: Engine | None = None
_SessionLocal: sessionmaker | None = None


def enable_sqlite_pragma(dbapi_connection, connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


def init_engine(database_url: str | None = None) -> Engine:
    global _engine, _SessionLocal
    url = database_url or config.database_url
    if url.startswith("sqlite:///"):
        db_path = url[len("sqlite:///") :]
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    _engine = create_engine(url, connect_args={"check_same_thread": False})
    event.listen(_engine, "connect", enable_sqlite_pragma)
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        return init_engine()
    return _engine


def session_local() -> sessionmaker:
    if _SessionLocal is None:
        init_engine()
    assert _SessionLocal is not None
    return _SessionLocal


def get_session() -> Iterator[Session]:
    session = session_local()()
    try:
        yield session
    finally:
        session.close()


def create_all() -> None:
    # Import models so their tables are registered on Base.metadata.
    from proofgrid.db import models  # noqa: F401

    engine = get_engine()
    Base.metadata.create_all(bind=engine)
