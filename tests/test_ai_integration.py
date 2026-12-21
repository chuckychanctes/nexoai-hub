from uuid import UUID

import httpx

from backend.models.integration import Integration
from backend.security.encryption import decrypt_credentials
from integrations.ai.client import AIClient


def _register_and_login(client, email: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "AI User",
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


def _create_project(client, token: str, name: str = "Nexo AI Project") -> str:
    res = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": name, "description": "AI & Agents"},
    )
    assert res.status_code == 201
    return res.json()["data"]["id"]


def test_configure_list_and_delete_ai_providers(client, session_factory):
    _, token = _register_and_login(client, "ai_owner@example.com")
    project_id = _create_project(client, token)

    missing_key = client.post(
        f"/api/v1/projects/{project_id}/integrations/ai",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "provider": "openai",
            "name": "Sin key",
            "model": "gpt-4o-mini",
        },
    )
    assert missing_key.status_code == 400
    assert missing_key.json()["error"]["code"] == "AI_API_KEY_REQUIRED"

    gem_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/ai",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "provider": "gemini",
            "name": "Gemini Principal",
            "model": "gemini-2.5-flash",
            "api_key": "AIza_SUPER_SECRET_GEMINI_KEY",
            "max_tokens_limit": 512,
        },
    )
    assert gem_res.status_code == 201
    gem_id = gem_res.json()["data"]["id"]
    assert "AIza_SUPER_SECRET_GEMINI_KEY" not in gem_res.text

    ollama_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/ai",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "provider": "ollama",
            "name": "Ollama Local",
            "model": "llama3.2:3b",
            "base_url": "http://127.0.0.1:11434",
        },
    )
    assert ollama_res.status_code == 201

    db = session_factory()
    try:
        stored = db.get(Integration, UUID(gem_id))
        assert stored is not None
        assert "AIza_SUPER_SECRET_GEMINI_KEY" not in stored.encrypted_credentials
        assert (
            decrypt_credentials(stored.encrypted_credentials)["api_key"]
            == "AIza_SUPER_SECRET_GEMINI_KEY"
        )
    finally:
        db.close()

    agents_res = client.get(
        f"/api/v1/projects/{project_id}/integrations/ai/agents",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert agents_res.status_code == 200
    assert len(agents_res.json()["data"]) == 6

    assert (
        client.delete(
            f"/api/v1/projects/{project_id}/integrations/ai/{gem_id}",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code
        == 200
    )


def test_ai_generate_with_agent_token_limit_and_fallback(client, monkeypatch):
    _, token = _register_and_login(client, "ai_gen@example.com")
    project_id = _create_project(client, token)

    primary_id = client.post(
        f"/api/v1/projects/{project_id}/integrations/ai",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "provider": "gemini",
            "name": "Gemini Primary",
            "model": "gemini-2.5-flash",
            "api_key": "AIza_PRIMARY_KEY",
            "max_tokens_limit": 256,
        },
    ).json()["data"]["id"]

    fallback_id = client.post(
        f"/api/v1/projects/{project_id}/integrations/ai",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "provider": "openai",
            "name": "OpenAI Backup",
            "model": "gpt-4o-mini",
            "api_key": "sk-BACKUP_KEY",
            "max_tokens_limit": 512,
        },
    ).json()["data"]["id"]

    seen_calls = []

    def fake_generate(self, config, *, prompt, system_prompt, temperature, max_tokens):
        seen_calls.append((config.provider, system_prompt, max_tokens))
        if config.provider == "gemini":
            raise httpx.ConnectError("Gemini timeout")
        return {"content": "Guion generado por respaldo", "usage": {"total": 42}}

    monkeypatch.setattr(AIClient, "generate", fake_generate)

    res = client.post(
        f"/api/v1/projects/{project_id}/integrations/ai/generate",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "integration_id": primary_id,
            "fallback_integration_id": fallback_id,
            "agent_role": "writer",
            "prompt": "Escribe un guion breve sobre el misterio de Roanoke",
            "max_tokens": 1000,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["used_fallback"] is True
    assert data["provider"] == "openai"
    assert data["max_tokens_applied"] == 512
    assert "Guionista" in seen_calls[0][1]
    assert seen_calls[0][2] == 256


def test_ai_unknown_agent_and_error_without_fallback(client, monkeypatch):
    _, token = _register_and_login(client, "ai_err@example.com")
    project_id = _create_project(client, token)

    provider_id = client.post(
        f"/api/v1/projects/{project_id}/integrations/ai",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "provider": "anthropic",
            "name": "Claude",
            "model": "claude-3-5-sonnet",
            "api_key": "sk-ant-TEST",
        },
    ).json()["data"]["id"]

    bad_agent = client.post(
        f"/api/v1/projects/{project_id}/integrations/ai/generate",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "integration_id": provider_id,
            "agent_role": "inexistente",
            "prompt": "Hola",
        },
    )
    assert bad_agent.status_code == 404
    assert bad_agent.json()["error"]["code"] == "AGENT_NOT_FOUND"

    def fake_fail(self, config, *, prompt, system_prompt, temperature, max_tokens):
        raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(AIClient, "generate", fake_fail)

    fail_res = client.post(
        f"/api/v1/projects/{project_id}/integrations/ai/generate",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "integration_id": provider_id,
            "prompt": "Hola",
        },
    )
    assert fail_res.status_code == 502
    assert fail_res.json()["error"]["code"] == "AI_GENERATION_FAILED"
