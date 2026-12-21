import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from backend.models.api_key import APIKey
from backend.models.project import Project
from backend.models.project_member import ProjectMember
from backend.models.user import User
from backend.security.api_keys import generate_api_key
from backend.security.password import hash_password
from backend.security.roles import ProjectRole
from backend.security.scopes import APIKeyScope
from mcp_server.server import create_mcp_server


def _extract_tool_json(result) -> dict:
    content = result[0] if isinstance(result, tuple) else result
    return json.loads(content[0].text)


@pytest.mark.anyio
async def test_mcp_lists_tools_resources_and_prompts(session_factory):
    server = create_mcp_server(session_factory=session_factory)

    tools = await server.list_tools()
    tool_names = {tool.name for tool in tools}
    assert {
        "system_health",
        "list_modules",
        "get_module_info",
        "get_project_details",
    }.issubset(tool_names)

    resources = await server.list_resources()
    resource_uris = {str(res.uri) for res in resources}
    assert "nexoai://system/info" in resource_uris
    assert "nexoai://modules/catalog" in resource_uris

    prompts = await server.list_prompts()
    prompt_names = {prompt.name for prompt in prompts}
    assert {"analyze_project_setup", "integration_checklist"}.issubset(prompt_names)


@pytest.mark.anyio
async def test_mcp_system_and_module_tools(session_factory):
    server = create_mcp_server(session_factory=session_factory)

    health_result = await server.call_tool("system_health", {})
    health_data = _extract_tool_json(health_result)
    assert health_data["status"] == "ok"

    active_modules = _extract_tool_json(
        await server.call_tool("list_modules", {"status": "active"})
    )
    active_ids = {m["id"] for m in active_modules["modules"]}
    assert {"backend", "database", "mcp"}.issubset(active_ids)

    mcp_info = _extract_tool_json(
        await server.call_tool("get_module_info", {"module_id": "mcp"})
    )
    assert mcp_info["id"] == "mcp"
    assert mcp_info["status"] == "active"

    missing_info = _extract_tool_json(
        await server.call_tool("get_module_info", {"module_id": "no_existe"})
    )
    assert missing_info["error"] is True
    assert missing_info["code"] == "MODULE_NOT_FOUND"


@pytest.mark.anyio
async def test_mcp_get_project_details_with_valid_and_invalid_api_key(session_factory):
    db = session_factory()
    try:
        user = User(
            email="mcpowner@example.com",
            full_name="MCP Owner",
            password_hash=hash_password("StrongPassword123!"),
        )
        project = Project(
            name="Proyecto MCP",
            description="Proyecto conectado por MCP",
            status="active",
        )
        db.add_all([user, project])
        db.commit()
        db.refresh(user)
        db.refresh(project)

        membership = ProjectMember(
            user_id=user.id,
            project_id=project.id,
            role=ProjectRole.OWNER.value,
        )
        raw_key, key_id, key_hash = generate_api_key()
        api_key = APIKey(
            name="MCP Client Key",
            key_id=key_id,
            key_hash=key_hash,
            project_id=project.id,
            created_by=user.id,
            scopes=[APIKeyScope.PROJECT_READ.value],
            is_active=True,
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        db.add_all([membership, api_key])
        db.commit()
        project_id = str(project.id)
    finally:
        db.close()

    server = create_mcp_server(session_factory=session_factory)

    valid_data = _extract_tool_json(
        await server.call_tool(
            "get_project_details",
            {"project_id": project_id, "api_key": raw_key},
        )
    )
    assert valid_data["id"] == project_id
    assert valid_data["name"] == "Proyecto MCP"
    assert valid_data["status"] == "active"

    invalid_key_data = _extract_tool_json(
        await server.call_tool(
            "get_project_details",
            {"project_id": project_id, "api_key": "nxh_0000000000000000_invalid"},
        )
    )
    assert invalid_key_data["error"] is True

    wrong_project_data = _extract_tool_json(
        await server.call_tool(
            "get_project_details",
            {"project_id": str(uuid4()), "api_key": raw_key},
        )
    )
    assert wrong_project_data["error"] is True

    bad_uuid_data = _extract_tool_json(
        await server.call_tool(
            "get_project_details",
            {"project_id": "not-a-uuid", "api_key": raw_key},
        )
    )
    assert bad_uuid_data["error"] is True
    assert bad_uuid_data["code"] == "INVALID_PROJECT_ID"


@pytest.mark.anyio
async def test_mcp_resources_and_prompts(session_factory):
    server = create_mcp_server(session_factory=session_factory)

    sys_contents = await server.read_resource("nexoai://system/info")
    sys_data = json.loads(sys_contents[0].content)
    assert sys_data["modulos"]["mcp"] == "active"

    cat_contents = await server.read_resource("nexoai://modules/catalog")
    cat_data = json.loads(cat_contents[0].content)
    assert cat_data["summary"]["total"] == 12
    assert cat_data["summary"]["active"] >= 3

    prompt_result = await server.get_prompt(
        "analyze_project_setup",
        {"project_name": "Archivo Enigma"},
    )
    assert "Archivo Enigma" in prompt_result.messages[0].content.text
