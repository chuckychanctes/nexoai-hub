import hashlib
import hmac
import json
from uuid import UUID

import httpx

from backend.models.integration import Integration
from backend.security.encryption import decrypt_credentials
from integrations.whatsapp.client import WhatsAppClient


def _register_and_login(client, email: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "WhatsApp User",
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


def _create_project(client, token: str, name: str = "Sublimacion WA") -> str:
    res = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": name, "description": "WhatsApp business"},
    )
    assert res.status_code == 201
    return res.json()["data"]["id"]


def test_configure_list_and_delete_whatsapp_integration(client, session_factory):
    _, token = _register_and_login(client, "wa_owner@example.com")
    project_id = _create_project(client, token)

    create_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/whatsapp",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "WhatsApp Ventas",
            "phone_number_id": "123456789012345",
            "waba_id": "9988776655",
            "access_token": "EAAB_SUPER_SECRET_META_TOKEN",
            "verify_token": "mi_verify_token_seguro",
            "app_secret": "meta_app_secret_12345",
        },
    )
    assert create_res.status_code == 201
    data = create_res.json()["data"]
    integration_id = data["id"]
    assert data["has_app_secret"] is True
    assert "EAAB_SUPER_SECRET_META_TOKEN" not in create_res.text
    assert "mi_verify_token_seguro" not in create_res.text
    assert "meta_app_secret_12345" not in create_res.text

    db = session_factory()
    try:
        stored = db.get(Integration, UUID(integration_id))
        assert stored is not None
        assert "EAAB_SUPER_SECRET_META_TOKEN" not in stored.encrypted_credentials
        creds = decrypt_credentials(stored.encrypted_credentials)
        assert creds["access_token"] == "EAAB_SUPER_SECRET_META_TOKEN"
        assert creds["verify_token"] == "mi_verify_token_seguro"
        assert creds["app_secret"] == "meta_app_secret_12345"
    finally:
        db.close()

    list_res = client.get(
        f"/api/v1/projects/{project_id}/integrations/whatsapp",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_res.status_code == 200
    assert len(list_res.json()["data"]) == 1

    del_res = client.delete(
        f"/api/v1/projects/{project_id}/integrations/whatsapp/{integration_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_res.status_code == 200


def test_whatsapp_rbac_and_send_messages(client, monkeypatch):
    _, owner_token = _register_and_login(client, "wa_rbac_owner@example.com")
    op_id, op_token = _register_and_login(client, "wa_rbac_op@example.com")
    _, stranger_token = _register_and_login(client, "wa_rbac_stranger@example.com")

    project_id = _create_project(client, owner_token)
    assert (
        client.post(
            f"/api/v1/projects/{project_id}/members",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={"user_id": op_id, "role": "operator"},
        ).status_code
        == 201
    )

    op_config = client.post(
        f"/api/v1/projects/{project_id}/integrations/whatsapp",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "name": "Blocked",
            "phone_number_id": "111222333",
            "access_token": "EAAB_TOKEN_123456",
            "verify_token": "verify_123456",
        },
    )
    assert op_config.status_code == 403

    owner_config = client.post(
        f"/api/v1/projects/{project_id}/integrations/whatsapp",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "name": "WA Soporte",
            "phone_number_id": "111222333",
            "access_token": "EAAB_TOKEN_123456",
            "verify_token": "verify_123456",
        },
    )
    assert owner_config.status_code == 201
    integration_id = owner_config.json()["data"]["id"]

    sent_calls = []

    def fake_post(self, config, body):
        sent_calls.append((config, body))
        return {"messages": [{"id": "wamid.12345"}]}

    monkeypatch.setattr(WhatsAppClient, "_post_message", fake_post)

    text_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/whatsapp/send-text",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "integration_id": integration_id,
            "to": "5491122334455",
            "text": "Tu pedido esta listo",
        },
    )
    assert text_res.status_code == 200
    assert text_res.json()["data"]["status"] == "sent"
    assert sent_calls[0][1]["type"] == "text"

    tpl_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/whatsapp/send-template",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "integration_id": integration_id,
            "to": "5491122334455",
            "template_name": "pedido_confirmado",
            "language_code": "es",
        },
    )
    assert tpl_res.status_code == 200
    assert tpl_res.json()["data"]["template_name"] == "pedido_confirmado"
    assert sent_calls[1][1]["type"] == "template"

    stranger_res = client.get(
        f"/api/v1/projects/{project_id}/integrations/whatsapp",
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert stranger_res.status_code == 404


def test_whatsapp_webhook_verification_and_signature(client):
    _, token = _register_and_login(client, "wa_webhook@example.com")
    project_id = _create_project(client, token)

    app_secret = "super_secret_meta_webhook_key"
    verify_token = "verify_token_nexoai"

    create_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/whatsapp",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "WA Webhook",
            "phone_number_id": "555666777",
            "access_token": "EAAB_TOKEN_WEBHOOK",
            "verify_token": verify_token,
            "app_secret": app_secret,
        },
    )
    integration_id = create_res.json()["data"]["id"]

    ok_challenge = client.get(
        f"/api/v1/webhooks/whatsapp/{integration_id}",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": verify_token,
            "hub.challenge": "987654321",
        },
    )
    assert ok_challenge.status_code == 200
    assert ok_challenge.text == "987654321"

    bad_challenge = client.get(
        f"/api/v1/webhooks/whatsapp/{integration_id}",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong_token",
            "hub.challenge": "987654321",
        },
    )
    assert bad_challenge.status_code == 403

    webhook_payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid.abc",
                                    "from": "5491199887766",
                                    "timestamp": "1734800000",
                                    "type": "text",
                                    "text": {"body": "Hola, quiero cotizar"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw_body = json.dumps(webhook_payload).encode("utf-8")
    valid_sig = (
        "sha256="
        + hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    )

    ok_event = client.post(
        f"/api/v1/webhooks/whatsapp/{integration_id}",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": valid_sig,
        },
    )
    assert ok_event.status_code == 200
    event_data = ok_event.json()["data"]
    assert event_data["received_messages"] == 1
    assert event_data["messages"][0]["text"] == "Hola, quiero cotizar"

    bad_event = client.post(
        f"/api/v1/webhooks/whatsapp/{integration_id}",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": "sha256=deadbeef",
        },
    )
    assert bad_event.status_code == 403
    assert bad_event.json()["error"]["code"] == "INVALID_WEBHOOK_SIGNATURE"


def test_whatsapp_send_error_returns_502(client, monkeypatch):
    _, token = _register_and_login(client, "wa_fail@example.com")
    project_id = _create_project(client, token)

    create_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/whatsapp",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "WA Fail",
            "phone_number_id": "123123123",
            "access_token": "EAAB_TOKEN_FAIL",
            "verify_token": "verify_fail_123",
        },
    )
    integration_id = create_res.json()["data"]["id"]

    def fake_fail(self, config, body):
        raise httpx.ConnectError("Meta API unreachable")

    monkeypatch.setattr(WhatsAppClient, "_post_message", fake_fail)

    res = client.post(
        f"/api/v1/projects/{project_id}/integrations/whatsapp/send-text",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "integration_id": integration_id,
            "to": "5491122334455",
            "text": "Hola",
        },
    )
    assert res.status_code == 502
    assert res.json()["error"]["code"] == "WHATSAPP_SEND_FAILED"
