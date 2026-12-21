from mcp.server.fastmcp import FastMCP


def register_prompts(mcp: FastMCP) -> None:
    """Registra plantillas de prompts reutilizables para clientes MCP."""

    @mcp.prompt()
    def analyze_project_setup(project_name: str) -> str:
        """Genera una guia para auditar la configuracion de un proyecto."""
        return (
            f"Analiza la configuracion del proyecto '{project_name}' en NexoAI Hub. "
            "Verifica sus modulos activos, permisos de miembros y vigencia de API Keys "
            "antes de habilitar automatizaciones externas."
        )

    @mcp.prompt()
    def integration_checklist(module_id: str) -> str:
        """Lista los pasos necesarios para activar una integracion pendiente."""
        return (
            f"Prepara un checklist tecnico para habilitar el modulo '{module_id}' en "
            "NexoAI Hub: credenciales requeridas, variables de entorno, webhooks y "
            "pruebas automatizadas."
        )
