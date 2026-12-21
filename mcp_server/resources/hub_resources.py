import json

from mcp.server.fastmcp import FastMCP

from backend.services.module_service import get_module_summary, get_modules
from backend.services.system_service import get_system_info


def register_resources(mcp: FastMCP) -> None:
    """Registra los recursos de solo lectura del servidor MCP."""

    @mcp.resource("nexoai://system/info")
    def system_info_resource() -> str:
        """Informacion general y estado de modulos de NexoAI Hub."""
        return json.dumps(get_system_info(), ensure_ascii=False, indent=2)

    @mcp.resource("nexoai://modules/catalog")
    def modules_catalog_resource() -> str:
        """Catalogo completo de modulos disponibles en NexoAI Hub."""
        payload = {
            "summary": get_module_summary(),
            "modules": [m.model_dump() for m in get_modules()],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)
