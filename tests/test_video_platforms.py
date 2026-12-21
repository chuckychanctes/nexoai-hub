from uuid import UUID

import httpx

from backend.models.integration import Integration
from backend.security.encryption import decrypt_credentials
from integrations.tiktok.client import TikTokClient
from integrations.youtube.client import YouTubeClient


def _register_and_login(client, email: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Video User",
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


def _create_project(client, token: str, name: str = "Archivo Enigma Video") -> str:
    res = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": name, "description": "YouTube & TikTok"},
    )
    assert res.status_code == 201
    return res.json()["data"]["id"]


def test_configure_list_and_delete_video_integrations(client, session_factory):
    _, token = _register_and_login(client, "video_owner@example.com")
    project_id = _create_project(client, token)

    yt_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/video",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "platform": "youtube",
            "name": "Canal Enigma YT",
            "account_id": "UC_ENIGMA_123",
            "access_token": "ya29_SUPER_SECRET_YOUTUBE_TOKEN",
            "require_approval": True,
        },
    )
    assert yt_res.status_code == 201
    yt_id = yt_res.json()["data"]["id"]
    assert "ya29_SUPER_SECRET_YOUTUBE_TOKEN" not in yt_res.text

    tt_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/video",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "platform": "tiktok",
            "name": "Cuenta Enigma TT",
            "account_id": "tt_open_999",
            "access_token": "act.SUPER_SECRET_TIKTOK_TOKEN",
            "require_approval": True,
        },
    )
    assert tt_res.status_code == 201

    db = session_factory()
    try:
        stored = db.get(Integration, UUID(yt_id))
        assert stored is not None
        assert "ya29_SUPER_SECRET_YOUTUBE_TOKEN" not in stored.encrypted_credentials
        assert (
            decrypt_credentials(stored.encrypted_credentials)["access_token"]
            == "ya29_SUPER_SECRET_YOUTUBE_TOKEN"
        )
    finally:
        db.close()

    list_all = client.get(
        f"/api/v1/projects/{project_id}/integrations/video",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_all.status_code == 200
    assert len(list_all.json()["data"]) == 2

    list_tt = client.get(
        f"/api/v1/projects/{project_id}/integrations/video",
        headers={"Authorization": f"Bearer {token}"},
        params={"platform": "tiktok"},
    )
    assert list_tt.status_code == 200
    assert len(list_tt.json()["data"]) == 1

    assert (
        client.delete(
            f"/api/v1/projects/{project_id}/integrations/video/{yt_id}",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code
        == 200
    )


def test_youtube_and_tiktok_approval_and_publish(client, monkeypatch):
    _, owner_token = _register_and_login(client, "vid_pub_owner@example.com")
    op_id, op_token = _register_and_login(client, "vid_pub_op@example.com")
    _, stranger_token = _register_and_login(client, "vid_pub_stranger@example.com")

    project_id = _create_project(client, owner_token)
    assert (
        client.post(
            f"/api/v1/projects/{project_id}/members",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={"user_id": op_id, "role": "operator"},
        ).status_code
        == 201
    )

    yt_id = client.post(
        f"/api/v1/projects/{project_id}/integrations/video",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "platform": "youtube",
            "name": "Enigma YT",
            "account_id": "UC_ENIGMA",
            "access_token": "ya29_TOKEN_PUBLISH",
            "require_approval": True,
        },
    ).json()["data"]["id"]

    tt_id = client.post(
        f"/api/v1/projects/{project_id}/integrations/video",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "platform": "tiktok",
            "name": "Enigma TT",
            "account_id": "tt_enigma",
            "access_token": "act.TOKEN_PUBLISH",
            "require_approval": True,
        },
    ).json()["data"]["id"]

    def fake_yt(self, method, config, path, *, params=None, json_body=None):
        if method == "POST" and path == "videos":
            return {"id": "yt_video_001", "status": json_body["status"]}
        if path == "channels":
            return {"items": [{"id": config.channel_id}]}
        if path == "search":
            return {"items": [{"id": {"videoId": "yt_video_001"}}]}
        return {"items": [{"id": "yt_video_001", "statistics": {"viewCount": "42"}}]}

    def fake_tt(self, method, config, path, *, json_body=None):
        if path == "post/publish/video/init/":
            return {"data": {"publish_id": "pub_tt_123"}}
        return {"data": {"status": "PUBLISH_COMPLETE"}}

    monkeypatch.setattr(YouTubeClient, "_request", fake_yt)
    monkeypatch.setattr(TikTokClient, "_request", fake_tt)

    yt_pending = client.post(
        f"/api/v1/projects/{project_id}/integrations/video/youtube/publish",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "integration_id": yt_id,
            "title": "Misterio en el Pacifico",
            "approved": False,
        },
    )
    assert yt_pending.status_code == 200
    assert yt_pending.json()["data"]["status"] == "pending_approval"

    yt_pub = client.post(
        f"/api/v1/projects/{project_id}/integrations/video/youtube/publish",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "integration_id": yt_id,
            "title": "Misterio en el Pacifico",
            "privacy_status": "private",
            "approved": True,
        },
    )
    assert yt_pub.status_code == 200
    assert yt_pub.json()["data"]["status"] == "published"
    assert yt_pub.json()["data"]["provider_response"]["id"] == "yt_video_001"

    yt_stats = client.get(
        f"/api/v1/projects/{project_id}/integrations/video/{yt_id}/youtube/videos/yt_video_001/stats",
        headers={"Authorization": f"Bearer {op_token}"},
    )
    assert yt_stats.status_code == 200
    assert yt_stats.json()["data"]["items"][0]["statistics"]["viewCount"] == "42"

    tt_pub = client.post(
        f"/api/v1/projects/{project_id}/integrations/video/tiktok/publish",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "integration_id": tt_id,
            "title": "Short Enigma #1",
            "video_url": "https://cdn.example.com/enigma_short.mp4",
            "approved": True,
        },
    )
    assert tt_pub.status_code == 200
    assert tt_pub.json()["data"]["provider_response"]["data"]["publish_id"] == (
        "pub_tt_123"
    )

    tt_status = client.get(
        f"/api/v1/projects/{project_id}/integrations/video/{tt_id}/tiktok/status/pub_tt_123",
        headers={"Authorization": f"Bearer {op_token}"},
    )
    assert tt_status.status_code == 200
    assert tt_status.json()["data"]["data"]["status"] == "PUBLISH_COMPLETE"

    assert (
        client.get(
            f"/api/v1/projects/{project_id}/integrations/video",
            headers={"Authorization": f"Bearer {stranger_token}"},
        ).status_code
        == 404
    )


def test_video_platform_error_returns_502(client, monkeypatch):
    _, token = _register_and_login(client, "vid_err@example.com")
    project_id = _create_project(client, token)

    tt_id = client.post(
        f"/api/v1/projects/{project_id}/integrations/video",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "platform": "tiktok",
            "name": "TT Fail",
            "account_id": "tt_fail",
            "access_token": "act.FAIL_TOKEN_123",
            "require_approval": False,
        },
    ).json()["data"]["id"]

    def fake_fail(self, method, config, path, *, json_body=None):
        raise httpx.ConnectError("TikTok API unreachable")

    monkeypatch.setattr(TikTokClient, "_request", fake_fail)

    res = client.post(
        f"/api/v1/projects/{project_id}/integrations/video/tiktok/publish",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "integration_id": tt_id,
            "title": "Fallo",
            "video_url": "https://cdn.example.com/fail.mp4",
            "approved": True,
        },
    )
    assert res.status_code == 502
    assert res.json()["error"]["code"] == "TIKTOK_PUBLISH_FAILED"
