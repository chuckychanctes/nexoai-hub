from uuid import UUID

import httpx

from backend.models.integration import Integration
from backend.security.encryption import decrypt_credentials
from integrations.meta_client import MetaGraphClient


def _register_and_login(client, email: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Meta User",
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


def _create_project(client, token: str, name: str = "Bonsai Store") -> str:
    res = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": name, "description": "Meta channels"},
    )
    assert res.status_code == 201
    return res.json()["data"]["id"]


def test_configure_list_and_delete_meta_integration(client, session_factory):
    _, token = _register_and_login(client, "meta_owner@example.com")
    project_id = _create_project(client, token)

    create_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/meta",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Meta Principal",
            "page_id": "100200300",
            "ig_user_id": "17841400001",
            "access_token": "EAAG_META_GRAPH_SECRET_TOKEN",
            "require_approval": True,
        },
    )
    assert create_res.status_code == 201
    data = create_res.json()["data"]
    integration_id = data["id"]
    assert "EAAG_META_GRAPH_SECRET_TOKEN" not in create_res.text

    db = session_factory()
    try:
        stored = db.get(Integration, UUID(integration_id))
        assert stored is not None
        assert "EAAG_META_GRAPH_SECRET_TOKEN" not in stored.encrypted_credentials
        assert (
            decrypt_credentials(stored.encrypted_credentials)["access_token"]
            == "EAAG_META_GRAPH_SECRET_TOKEN"
        )
    finally:
        db.close()

    list_res = client.get(
        f"/api/v1/projects/{project_id}/integrations/meta",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_res.status_code == 200
    assert len(list_res.json()["data"]) == 1

    del_res = client.delete(
        f"/api/v1/projects/{project_id}/integrations/meta/{integration_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_res.status_code == 200


def test_meta_approval_guard_and_publish_flow(client, monkeypatch):
    _, owner_token = _register_and_login(client, "meta_pub_owner@example.com")
    op_id, op_token = _register_and_login(client, "meta_pub_op@example.com")
    _, stranger_token = _register_and_login(client, "meta_pub_stranger@example.com")

    project_id = _create_project(client, owner_token)
    assert (
        client.post(
            f"/api/v1/projects/{project_id}/members",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={"user_id": op_id, "role": "operator"},
        ).status_code
        == 201
    )

    create_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/meta",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "name": "Meta Bonsai",
            "page_id": "222333444",
            "ig_user_id": "17841499999",
            "access_token": "EAAG_META_PUBLISH_TOKEN",
            "require_approval": True,
        },
    )
    integration_id = create_res.json()["data"]["id"]

    calls = []

    def fake_request(self, method, config, path, *, params=None, data=None):
        calls.append((method, path, params, data))
        if path.endswith("/media"):
            return {"id": "container_123"}
        if path.endswith("/media_publish"):
            return {"id": "ig_media_456"}
        if path.endswith("/feed"):
            return {"id": "fb_post_789"}
        if path.endswith("/insights"):
            return {"data": [{"name": "impressions", "values": [{"value": 150}]}]}
        return {"data": []}

    monkeypatch.setattr(MetaGraphClient, "_request", fake_request)

    pending_fb = client.post(
        f"/api/v1/projects/{project_id}/integrations/meta/facebook/publish",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "integration_id": integration_id,
            "message": "Nuevo bonsai disponible",
            "approved": False,
        },
    )
    assert pending_fb.status_code == 200
    assert pending_fb.json()["data"]["status"] == "pending_approval"
    assert len(calls) == 0

    published_fb = client.post(
        f"/api/v1/projects/{project_id}/integrations/meta/facebook/publish",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "integration_id": integration_id,
            "message": "Nuevo bonsai disponible",
            "approved": True,
        },
    )
    assert published_fb.status_code == 200
    assert published_fb.json()["data"]["status"] == "published"
    assert published_fb.json()["data"]["provider_response"]["id"] == "fb_post_789"

    published_ig = client.post(
        f"/api/v1/projects/{project_id}/integrations/meta/instagram/publish",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "integration_id": integration_id,
            "image_url": "https://cdn.example.com/bonsai.jpg",
            "caption": "Bonsai Ficus",
            "approved": True,
        },
    )
    assert published_ig.status_code == 200
    assert published_ig.json()["data"]["status"] == "published"
    assert published_ig.json()["data"]["provider_response"]["id"] == "ig_media_456"

    insights_res = client.get(
        f"/api/v1/projects/{project_id}/integrations/meta/{integration_id}/insights",
        headers={"Authorization": f"Bearer {op_token}"},
        params={"target": "instagram"},
    )
    assert insights_res.status_code == 200
    assert insights_res.json()["data"]["data"][0]["name"] == "impressions"

    stranger_res = client.get(
        f"/api/v1/projects/{project_id}/integrations/meta",
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert stranger_res.status_code == 404


def test_meta_api_error_returns_502(client, monkeypatch):
    _, token = _register_and_login(client, "meta_err@example.com")
    project_id = _create_project(client, token)

    create_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/meta",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Meta Fail",
            "page_id": "999888777",
            "access_token": "EAAG_META_FAIL_TOKEN",
            "require_approval": False,
        },
    )
    integration_id = create_res.json()["data"]["id"]

    def fake_fail(self, method, config, path, *, params=None, data=None):
        raise httpx.ConnectError("Meta Graph unreachable")

    monkeypatch.setattr(MetaGraphClient, "_request", fake_fail)

    res = client.post(
        f"/api/v1/projects/{project_id}/integrations/meta/facebook/publish",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "integration_id": integration_id,
            "message": "Prueba error",
            "approved": True,
        },
    )
    assert res.status_code == 502
    assert res.json()["error"]["code"] == "META_PUBLISH_FAILED"
