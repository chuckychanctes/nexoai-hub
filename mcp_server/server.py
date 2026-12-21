from collections.abc import Callable

from mcp.server.fastmcp import FastMCP
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.database.session import SessionLocal
from mcp_server.prompts import register_prompts
from mcp_server.resources import register_resources
from mcp_server.tools import register_tools


def create_mcp_server(
    session_factory: Callable[[], Session] = SessionLocal,
) -> FastMCP:
    """Crea y configura la instancia del servidor MCP de NexoAI Hub."""
    server = FastMCP(
        name=f"{settings.app_name} MCP",
    )

    register_tools(server, session_factory=session_factory)
    register_resources(server)
    register_prompts(server)

    return server


mcp = create_mcp_server()


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
