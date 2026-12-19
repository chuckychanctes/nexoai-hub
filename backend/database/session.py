from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from backend.core.config import BASE_DIR, settings

database_url = make_url(settings.database_url)

connect_args = {}

if database_url.get_backend_name() == "sqlite":
    connect_args["check_same_thread"] = False

    if database_url.database not in (None, "", ":memory:"):
        database_path = Path(database_url.database)

        if not database_path.is_absolute():
            database_path = BASE_DIR / database_path

        database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        database_url = database_url.set(database=str(database_path))


engine = create_engine(
    database_url,
    echo=settings.database_echo,
    connect_args=connect_args,
    pool_pre_ping=True,
)


if database_url.get_backend_name() == "sqlite":

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()

    try:
        yield db

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
