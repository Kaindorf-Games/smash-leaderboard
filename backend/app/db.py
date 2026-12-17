from collections.abc import Iterator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str):
    kwargs = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        from sqlalchemy.pool import StaticPool

        kwargs = {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool}
    return create_engine(url, **kwargs)


engine = make_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_columns(eng) -> None:
    """Add columns introduced after the first release to existing databases.

    create_all() only creates missing tables, not missing columns.
    """
    added = {
        "tournaments": {
            "start_time": "TIMESTAMP WITH TIME ZONE",
            "match_interval": "INTEGER NOT NULL DEFAULT 10",
            "players_per_match": "INTEGER NOT NULL DEFAULT 4",
            "advance_per_match": "INTEGER NOT NULL DEFAULT 2",
        },
        "matches": {
            "time_override": "TIMESTAMP WITH TIME ZONE",
        },
        "match_entries": {
            "swapped_with_id": "INTEGER",
        },
    }
    insp = inspect(eng)
    with eng.begin() as conn:
        for table, cols in added.items():
            if not insp.has_table(table):
                continue
            existing = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in cols.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
