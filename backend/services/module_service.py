from backend.core.exceptions import NexoAIException
from backend.schemas.module import ModuleSchema

MODULES = [
    ModuleSchema(
        id="backend",
        name="Backend",
        description="Nucleo de NexoAI Hub",
        category="system",
        status="active",
    ),
    ModuleSchema(
        id="mcp",
        name="MCP Server",
        description="Herramientas para inteligencia artificial",
        category="ai",
        status="active",
    ),
    ModuleSchema(
        id="database",
        name="Database",
        description="Persistencia de datos",
        category="system",
        status="active",
    ),
    ModuleSchema(
        id="whatsapp",
        name="WhatsApp",
        description="Mensajeria y atencion al cliente",
        category="messaging",
        status="active",
    ),
    ModuleSchema(
        id="instagram",
        name="Instagram",
        description="Integracion con Instagram",
        category="social",
        status="active",
    ),
    ModuleSchema(
        id="facebook",
        name="Facebook",
        description="Integracion con Facebook",
        category="social",
        status="active",
    ),
    ModuleSchema(
        id="tiktok",
        name="TikTok",
        description="Gestion de contenido",
        category="social",
        status="active",
    ),
    ModuleSchema(
        id="youtube",
        name="YouTube",
        description="Gestion de videos",
        category="social",
        status="active",
    ),
    ModuleSchema(
        id="email",
        name="Email",
        description="Gestion de correo electronico",
        category="communication",
        status="active",
    ),
    ModuleSchema(
        id="voice",
        name="Voice",
        description="Voz y transcripcion de audio",
        category="ai",
        status="active",
    ),
    ModuleSchema(
        id="ai",
        name="Artificial Intelligence",
        description="Integracion con modelos de IA",
        category="ai",
        status="active",
    ),
    ModuleSchema(
        id="n8n",
        name="n8n",
        description="Automatizacion de procesos",
        category="automation",
    ),
]


def get_modules():
    return MODULES


def get_module(module_id: str):
    for module in MODULES:
        if module.id == module_id:
            return module

    raise NexoAIException(
        message="Modulo no encontrado",
        status_code=404,
        code="MODULE_NOT_FOUND",
    )


def get_module_summary():
    return {
        "total": len(MODULES),
        "active": sum(m.status == "active" for m in MODULES),
        "pending": sum(m.status == "pending" for m in MODULES),
        "disabled": sum(m.status == "disabled" for m in MODULES),
        "error": sum(m.status == "error" for m in MODULES),
    }
