import logging
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.core.config import Settings
from backend.core.exceptions import register_exception_handlers
from backend.core.logging import SensitiveDataFilter
from backend.main import create_app
from backend.models.project import Project
from backend.models.user import User
from backend.repositories.project_member_repository import ProjectMemberRepository
from backend.security.api_keys import generate_api_key
from backend.security.password import hash_password
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)

VALID_SECRET = "a" * 64


def test_production_rejects_debug():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            debug=True,
            jwt_secret_key=VALID_SECRET,
        )


def test_production_rejects_database_echo():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            debug=False,
            database_echo=True,
            jwt_secret_key=VALID_SECRET,
        )


def test_production_rejects_log_level_debug():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            debug=False,
            log_level="DEBUG",
            jwt_secret_key=VALID_SECRET,
        )


def test_production_accepts_safe_settings():
    prod_settings = Settings(
        _env_file=None,
        app_env="production",
        debug=False,
        database_echo=False,
        log_level="INFO",
        jwt_secret_key=VALID_SECRET,
    )

    assert prod_settings.app_env == "production"
    assert prod_settings.debug is False


def test_invalid_app_env_port_and_log_level():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="staging", jwt_secret_key=VALID_SECRET)

    for invalid_port in (0, 65536):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, app_port=invalid_port, jwt_secret_key=VALID_SECRET)

    with pytest.raises(ValidationError):
        Settings(_env_file=None, log_level="VERBOSE", jwt_secret_key=VALID_SECRET)


def test_short_jwt_secret_hides_input():
    short_secret = "super-secret-short-value"

    with pytest.raises(ValidationError) as exc_info:
        Settings(
            _env_file=None,
            jwt_secret_key=short_secret,
        )

    assert short_secret not in str(exc_info.value)


def test_auth_login_and_me_no_store_headers(client):
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "cachetest@example.com",
            "full_name": "Cache Test",
            "password": "StrongPassword123!",
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "cachetest@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert login_response.status_code == 200
    assert login_response.headers["Cache-Control"] == "no-store"
    assert login_response.headers["Pragma"] == "no-cache"

    token = login_response.json()["access_token"]
    me_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_response.status_code == 200
    assert me_response.headers["Cache-Control"] == "no-store"
    assert me_response.headers["Pragma"] == "no-cache"


def test_unknown_role_fails_closed(session_factory, monkeypatch):
    db = session_factory()
    try:
        user = User(
            email="unknownrole@example.com",
            full_name="Unknown Role",
            password_hash=hash_password("StrongPassword123!"),
        )
        project = Project(name="Fail Closed Project", description="Test")
        db.add_all([user, project])
        db.commit()
        db.refresh(user)
        db.refresh(project)

        monkeypatch.setattr(
            ProjectMemberRepository,
            "get_membership",
            lambda self, user_id, project_id: SimpleNamespace(role="superadmin_fake"),
        )

        with pytest.raises(Exception) as exc_info:
            require_project_permission(
                db,
                user,
                project.id,
                ProjectPermission.READ,
            )

        assert getattr(exc_info.value, "status_code", None) == 403
        assert getattr(exc_info.value, "code", None) == "PERMISSION_DENIED"
    finally:
        db.close()


def test_sensitive_data_filter_redacts_secrets():
    log_filter = SensitiveDataFilter()
    raw_key, _, _ = generate_api_key()

    record = logging.LogRecord(
        name="nexoai",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Auth header Bearer my.jwt.token key=%s password=MiClave123",
        args=(raw_key,),
        exc_info=None,
    )

    assert log_filter.filter(record) is True
    rendered = record.getMessage()
    assert "my.jwt.token" not in rendered
    assert raw_key not in rendered
    assert "MiClave123" not in rendered
    assert "Bearer [REDACTED]" in rendered
    assert "nxh_[REDACTED]" in rendered
    assert "password=[REDACTED]" in rendered


def test_unexpected_error_does_not_leak_details():
    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/boom")
    def boom():
        raise RuntimeError("secret database password leaked")

    with TestClient(test_app, raise_server_exceptions=False) as test_client:
        response = test_client.get("/boom")

    assert response.status_code == 500
    body = response.json()
    assert body == {
        "success": False,
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "Error interno del servidor",
        },
    }
    assert "secret database password leaked" not in response.text


def test_production_hides_docs_and_adds_security_headers():
    prod_settings = Settings(
        _env_file=None,
        app_env="production",
        debug=False,
        database_echo=False,
        log_level="INFO",
        jwt_secret_key=VALID_SECRET,
    )
    prod_app = create_app(prod_settings)

    with TestClient(prod_app) as prod_client:
        assert prod_client.get("/docs").status_code == 404
        assert prod_client.get("/redoc").status_code == 404
        assert prod_client.get("/openapi.json").status_code == 404

        health_response = prod_client.get("/health")
        assert health_response.status_code == 200
        assert health_response.headers["X-Content-Type-Options"] == "nosniff"
        assert health_response.headers["X-Frame-Options"] == "DENY"
        assert health_response.headers["Referrer-Policy"] == "no-referrer"
