from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.integration import Integration


class IntegrationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, integration: Integration) -> Integration:
        self.db.add(integration)
        self.db.flush()
        self.db.refresh(integration)
        return integration

    def get_by_id(self, integration_id: UUID) -> Integration | None:
        return self.db.get(Integration, integration_id)

    def list_by_project(
        self,
        project_id: UUID,
        provider: str | None = None,
    ) -> list[Integration]:
        stmt = select(Integration).where(Integration.project_id == project_id)
        if provider is not None:
            stmt = stmt.where(Integration.provider == provider)
        stmt = stmt.order_by(Integration.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def delete(self, integration: Integration) -> None:
        self.db.delete(integration)
        self.db.flush()
