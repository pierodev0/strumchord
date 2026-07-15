from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings

engine = create_engine(f"sqlite:///{settings.db_path}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def init_db():
    from app.models import Song, Chord
    Base.metadata.create_all(bind=engine)
    _migrate_schema()


def _migrate_schema():
    new_columns = {
        "bpm": "REAL",
        "time_signature": "TEXT",
        "beats_json": "TEXT",
        "downbeats_json": "TEXT",
        "beat_detector": "TEXT",
    }
    with engine.connect() as conn:
        existing = set(
            row[1]
            for row in conn.execute(
                text("PRAGMA table_info(songs)")
            ).fetchall()
        )
        for col, coltype in new_columns.items():
            if col not in existing:
                conn.execute(text(f"ALTER TABLE songs ADD COLUMN {col} {coltype}"))
        conn.commit()


def get_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
