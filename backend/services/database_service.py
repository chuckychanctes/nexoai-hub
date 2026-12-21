import logging

from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException

logger = logging.getLogger(__name__)

REQUIRED_TABLES = {
    "users",
    "projects",
    "project_members",
    "api_keys",
}


def get_database_status(db: Session) -> dict:
    try:
        db.execute(text("SELECT 1"))

        connection = db.connection()
        inspector = inspect(connection)

        tables = set(inspector.get_table_names())

        missing_tables = REQUIRED_TABLES - tables

        if missing_tables:
            logger.warning(
                "Tablas requeridas faltantes: %s",
                ", ".join(sorted(missing_tables)),
            )

            raise NexoAIException(
                message="Migraciones pendientes",
                status_code=503,
                code="DATABASE_NOT_READY",
            )

        return {
            "status": "connected",
            "engine": connection.dialect.name,
            "tables": sorted(tables),
            "total_tables": len(tables),
            "required_tables": sorted(REQUIRED_TABLES),
            "schema_ready": True,
        }

    except SQLAlchemyError:
        logger.exception("Error al verificar la base de datos")

        raise NexoAIException(
            message="Base de datos no disponible",
            status_code=503,
            code="DATABASE_UNAVAILABLE",
        ) from None
