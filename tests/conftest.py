import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import backend.models  # noqa: F401
from backend.database.base import Base
from backend.database.session import get_db
from backend.main import app
from backend.models.user import User
from backend.security.password import hash_password
from backend.security.token import create_access_token


@pytest.fixture
def test_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={
            "check_same_thread": False,
        },
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(
        dbapi_connection,
        connection_record,
    ):
        cursor = dbapi_connection.cursor()

        cursor.execute("PRAGMA foreign_keys=ON")

        cursor.close()

    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def session_factory(test_engine):
    return sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )


@pytest.fixture
def client(session_factory):
    def override_get_db():
        db = session_factory()

        try:
            yield db

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def admin_client(client, session_factory):
    with session_factory() as db:
        user = User(
            email="admin@example.com",
            full_name="Administrador de pruebas",
            password_hash=hash_password("PruebaSegura123!"),
            is_active=True,
            is_superuser=True,
        )

        db.add(user)
        db.commit()

        token = create_access_token(user.id)

    client.headers.update({"Authorization": f"Bearer {token}"})

    try:
        yield client

    finally:
        client.headers.pop(
            "Authorization",
            None,
        )
