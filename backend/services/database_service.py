import logging

from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException

logger = logging.getLogger(__name__)


def get_database_status(db: Session):
    try:
        db.execute(text("SELECT 1"))

        inspector = inspect(db.connection())

        tables = inspector.get_table_names()

        if "projects" not in tables:
            raise NexoAIException(
                message="Migraciones pendientes",
                status_code=503,
                code="DATABASE_NOT_READY",
            )

        return {
            "status": "connected",
            "engine": db.get_bind().dialect.name,
            "tables": sorted(tables),
            "total_tables": len(tables),
        }

    except SQLAlchemyError:
        logger.exception("Error de conexion con la base de datos")

        raise NexoAIException(
            message="Base de datos no disponible",
            status_code=503,
            code="DATABASE_UNAVAILABLE",
        ) from None
