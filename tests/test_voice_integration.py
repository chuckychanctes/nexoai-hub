from uuid import UUID

import httpx

from backend.models.integration import Integration
from backend.security.encryption import decrypt_credentials
from integrations.voice.client import VoiceClient


def _register_and_login(client, email: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Voice User",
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


def _create_project(client, token: str, name: str = "Enigma Audio") -> str:
    res = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": name, "description": "Voice & FFmpeg"},
    )
    assert res.status_code == 201
    return res.json()["data"]["id"]


def test_voice_requires_consent_and_encrypts_key(client, session_factory):
    _, token = _register_and_login(client, "voice_owner@example.com")
    project_id = _create_project(client, token)

    no_consent = client.post(
        f"/api/v1/projects/{project_id}/integrations/voice",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "provider": "elevenlabs",
            "name": "Narrador Enigma",
            "api_key": "xi_SECRET_VOICE_KEY",
            "consent_confirmed": False,
        },
    )
    assert no_consent.status_code == 400
    assert no_consent.json()["error"]["code"] == "VOICE_CONSENT_REQUIRED"

    ok_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/voice",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "provider": "elevenlabs",
            "name": "Narrador Enigma",
            "api_key": "xi_SECRET_VOICE_KEY",
            "default_voice": "narrator_es",
            "consent_confirmed": True,
        },
    )
    assert ok_res.status_code == 201
    integration_id = ok_res.json()["data"]["id"]
    assert "xi_SECRET_VOICE_KEY" not in ok_res.text

    db = session_factory()
    try:
        stored = db.get(Integration, UUID(integration_id))
        assert stored is not None
        assert "xi_SECRET_VOICE_KEY" not in stored.encrypted_credentials
        assert (
            decrypt_credentials(stored.encrypted_credentials)["api_key"]
            == "xi_SECRET_VOICE_KEY"
        )
    finally:
        db.close()

    assert (
        client.delete(
            f"/api/v1/projects/{project_id}/integrations/voice/{integration_id}",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code
        == 200
    )


def test_subtitles_and_ffmpeg_compose_plan(client):
    _, token = _register_and_login(client, "media_owner@example.com")
    project_id = _create_project(client, token)

    caps = client.get(
        f"/api/v1/projects/{project_id}/integrations/voice/capabilities",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert caps.status_code == 200
    assert ".mp3" in caps.json()["data"]["allowed_audio_extensions"]

    srt_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/voice/subtitles",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "segments": [
                {"start": 0.0, "end": 2.5, "text": "Bienvenidos a Archivo Enigma"},
                {"start": 2.5, "end": 6.0, "text": "Hoy exploramos un nuevo caso"},
            ]
        },
    )
    assert srt_res.status_code == 200
    srt = srt_res.json()["data"]["content"]
    assert "00:00:00,000 --> 00:00:02,500" in srt
    assert "Archivo Enigma" in srt

    vertical_plan = client.post(
        f"/api/v1/projects/{project_id}/integrations/voice/compose-plan",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "image_filename": "portada.png",
            "audio_filename": "narracion.mp3",
            "output_filename": "short.mp4",
            "vertical": True,
        },
    )
    assert vertical_plan.status_code == 200
    plan_data = vertical_plan.json()["data"]
    assert plan_data["orientation"] == "vertical"
    assert "720:1280" in " ".join(plan_data["command"])

    bad_path = client.post(
        f"/api/v1/projects/{project_id}/integrations/voice/compose-plan",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "image_filename": "../secreto.png",
            "audio_filename": "narracion.mp3",
            "output_filename": "short.mp4",
        },
    )
    assert bad_path.status_code == 400
    assert bad_path.json()["error"]["code"] == "INVALID_MEDIA_FILENAME"


def test_tts_success_and_error_returns_502(client, monkeypatch):
    _, token = _register_and_login(client, "tts_owner@example.com")
    project_id = _create_project(client, token)

    integration_id = client.post(
        f"/api/v1/projects/{project_id}/integrations/voice",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "provider": "openai_whisper",
            "name": "OpenAI Voice",
            "api_key": "sk-VOICE_TEST_KEY",
            "consent_confirmed": True,
        },
    ).json()["data"]["id"]

    def fake_tts(self, config, *, text, voice, output_format):
        return b"FAKE_MP3_BYTES_12345"

    monkeypatch.setattr(VoiceClient, "synthesize_speech", fake_tts)

    ok_tts = client.post(
        f"/api/v1/projects/{project_id}/integrations/voice/tts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "integration_id": integration_id,
            "text": "Hola mundo",
            "output_format": "mp3",
        },
    )
    assert ok_tts.status_code == 200
    assert ok_tts.json()["data"]["size_bytes"] == len(b"FAKE_MP3_BYTES_12345")

    def fake_fail(self, config, *, text, voice, output_format):
        raise httpx.ConnectError("TTS unreachable")

    monkeypatch.setattr(VoiceClient, "synthesize_speech", fake_fail)

    fail_tts = client.post(
        f"/api/v1/projects/{project_id}/integrations/voice/tts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "integration_id": integration_id,
            "text": "Hola mundo",
        },
    )
    assert fail_tts.status_code == 502
    assert fail_tts.json()["error"]["code"] == "VOICE_TTS_FAILED"
