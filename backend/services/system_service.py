from backend.core.config import settings


def get_system_info():
    return {
        "nombre": settings.app_name,
        "version": settings.app_version,
        "etapa": 2,
        "modulos": {
            "backend": "active",
            "mcp": "pending",
            "database": "pending",
            "integrations": "pending",
            "automations": "pending",
        },
    }


def get_health_status():
    return {
        "status": "ok",
        "service": settings.app_name,
    }
