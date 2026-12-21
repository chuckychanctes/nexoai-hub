from collections.abc import Callable
from uuid import UUID

from mcp.server.fastmcp import FastMCP
from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.repositories.project_repository import ProjectRepository
from backend.security.scopes import APIKeyScope
from backend.services.api_key_service import APIKeyService
from backend.services.module_service import (
    get_module,
    get_module_summary,
    get_modules,
)
from backend.services.system_service import get_health_status


def register_tools(
    mcp: FastMCP,
    session_factory: Callable[[], Session],
) -> None:
    """Registra las herramientas MCP del hub."""

    @mcp.tool()
    def system_health() -> dict:
        """Consulta el estado de salud actual de NexoAI Hub."""
        return get_health_status()

    @mcp.tool()
    def list_modules(status: str | None = None) -> dict:
        """Lista los modulos registrados en NexoAI Hub y su resumen."""
        modules = get_modules()
        if status is not None:
            normalized = status.strip().lower()
            modules = [m for m in modules if m.status == normalized]

        return {
            "summary": get_module_summary(),
            "modules": [m.model_dump() for m in modules],
        }

    @mcp.tool()
    def get_module_info(module_id: str) -> dict:
        """Obtiene el detalle de un modulo por su identificador."""
        try:
            module = get_module(module_id.strip().lower())
        except NexoAIException as exc:
            return {
                "error": True,
                "code": exc.code,
                "message": exc.message,
            }

        return module.model_dump()

    @mcp.tool()
    def get_project_details(project_id: str, api_key: str) -> dict:
        """Consulta un proyecto activo usando una API Key con scope project:read."""
        try:
            parsed_project_id = UUID(project_id)
        except ValueError:
            return {
                "error": True,
                "code": "INVALID_PROJECT_ID",
                "message": "El identificador de proyecto no es un UUID valido",
            }

        db = session_factory()
        try:
            service = APIKeyService(db)
            authorized_key = service.authorize_api_key(
                api_key,
                parsed_project_id,
                APIKeyScope.PROJECT_READ,
            )

            project = ProjectRepository(db).get_by_id(authorized_key.project_id)
            if project is None or project.status != "active":
                return {
                    "error": True,
                    "code": "PROJECT_NOT_FOUND",
                    "message": "Proyecto no encontrado",
                }

            return {
                "id": str(project.id),
                "name": project.name,
                "description": project.description,
                "status": project.status,
                "created_at": project.created_at.isoformat(),
                "updated_at": project.updated_at.isoformat(),
            }
        except NexoAIException as exc:
            return {
                "error": True,
                "code": exc.code,
                "message": exc.message,
            }
        finally:
            db.close()
