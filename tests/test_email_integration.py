import smtplib
from uuid import UUID

from backend.models.integration import Integration
from backend.security.encryption import decrypt_credentials, encrypt_credentials
from integrations.email.client import EmailClient


def _register_and_login(client, email: str, name: str = "Test User") -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": name,
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["data"]["id"]

    login = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    return user_id, login.json()["access_token"]


def _create_project(client, token: str, name: str = "Proyecto Correo") -> str:
    res = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": name, "description": "Test email"},
    )
    assert res.status_code == 201
    return res.json()["data"]["id"]


def test_credential_encryption_roundtrip():
    raw = {"password": "SuperSecretSMTPPassword!"}
    encrypted = encrypt_credentials(raw)
    assert "SuperSecretSMTPPassword!" not in encrypted
    assert decrypt_credentials(encrypted) == raw


def test_configure_list_and_delete_email_integration(client, session_factory):
    _, token = _register_and_login(client, "emailowner@example.com")
    project_id = _create_project(client, token)

    create_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/email",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "SMTP Principal",
            "smtp_host": "smtp.example.com",
            "smtp_port": 587,
            "username": "noreply@example.com",
            "password": "MySMTPPassword123",
            "sender_email": "noreply@example.com",
            "use_tls": True,
            "use_ssl": False,
        },
    )
    assert create_res.status_code == 201
    body = create_res.json()["data"]
    integration_id = body["id"]
    assert body["smtp_host"] == "smtp.example.com"
    assert "password" not in body
    assert "MySMTPPassword123" not in create_res.text

    db = session_factory()
    try:
        stored = db.get(Integration, UUID(integration_id))
        assert stored is not None
        assert "MySMTPPassword123" not in stored.encrypted_credentials
        assert decrypt_credentials(stored.encrypted_credentials)["password"] == (
            "MySMTPPassword123"
        )
    finally:
        db.close()

    list_res = client.get(
        f"/api/v1/projects/{project_id}/integrations/email",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_res.status_code == 200
    assert len(list_res.json()["data"]) == 1

    del_res = client.delete(
        f"/api/v1/projects/{project_id}/integrations/email/{integration_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_res.status_code == 200


def test_email_rbac_and_send_with_mock(client, monkeypatch):
    _, owner_token = _register_and_login(client, "owner_mail@example.com")
    op_id, op_token = _register_and_login(client, "operator_mail@example.com")
    _, stranger_token = _register_and_login(client, "stranger_mail@example.com")

    project_id = _create_project(client, owner_token)

    add_op = client.post(
        f"/api/v1/projects/{project_id}/members",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"user_id": op_id, "role": "operator"},
    )
    assert add_op.status_code == 201

    op_config = client.post(
        f"/api/v1/projects/{project_id}/integrations/email",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "name": "No permitido",
            "smtp_host": "smtp.example.com",
            "smtp_port": 587,
            "username": "op@example.com",
            "password": "Password123",
            "sender_email": "op@example.com",
        },
    )
    assert op_config.status_code == 403

    owner_config = client.post(
        f"/api/v1/projects/{project_id}/integrations/email",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "name": "SMTP Ventas",
            "smtp_host": "smtp.example.com",
            "smtp_port": 587,
            "username": "ventas@example.com",
            "password": "VentasPassword123",
            "sender_email": "ventas@example.com",
        },
    )
    assert owner_config.status_code == 201
    integration_id = owner_config.json()["data"]["id"]

    sent_calls = []

    def fake_send(self, config, payload):
        sent_calls.append((config, payload))

    monkeypatch.setattr(EmailClient, "send_email", fake_send)

    send_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/email/send",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "integration_id": integration_id,
            "to": "cliente@example.com",
            "subject": "Cotizacion lista",
            "body": "Hola, adjuntamos tu cotizacion.",
        },
    )
    assert send_res.status_code == 200
    assert send_res.json()["data"]["status"] == "sent"
    assert len(sent_calls) == 1
    assert sent_calls[0][0].password == "VentasPassword123"
    assert sent_calls[0][1].to == "cliente@example.com"

    draft_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/email/draft",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "subject_template": "Hola $nombre",
            "body_template": "Tu pedido $codigo esta listo.",
            "variables": {"nombre": "Ana", "codigo": "#104"},
        },
    )
    assert draft_res.status_code == 200
    assert draft_res.json()["data"]["subject"] == "Hola Ana"
    assert draft_res.json()["data"]["body"] == "Tu pedido #104 esta listo."

    stranger_res = client.get(
        f"/api/v1/projects/{project_id}/integrations/email",
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert stranger_res.status_code == 404


def test_email_send_failure_returns_502(client, monkeypatch):
    _, token = _register_and_login(client, "failmail@example.com")
    project_id = _create_project(client, token)

    config_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/email",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "SMTP Failing",
            "smtp_host": "smtp.example.com",
            "smtp_port": 587,
            "username": "user@example.com",
            "password": "Password123",
            "sender_email": "user@example.com",
        },
    )
    integration_id = config_res.json()["data"]["id"]

    def fake_fail(self, config, payload):
        raise smtplib.SMTPAuthenticationError(535, b"Auth failed")

    monkeypatch.setattr(EmailClient, "send_email", fake_fail)

    send_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/email/send",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "integration_id": integration_id,
            "to": "dest@example.com",
            "subject": "Test",
            "body": "Body",
        },
    )
    assert send_res.status_code == 502
    assert send_res.json()["error"]["code"] == "EMAIL_SEND_FAILED"
