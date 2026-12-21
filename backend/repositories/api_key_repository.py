from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.api_key import APIKey


class APIKeyRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_by_project(
        self,
        project_id: UUID,
    ) -> list[APIKey]:
        statement = (
            select(APIKey)
            .where(APIKey.project_id == project_id)
            .order_by(
                APIKey.created_at.desc(),
                APIKey.id,
            )
        )

        return list(self.db.scalars(statement).all())

    def get_by_id(
        self,
        api_key_id: UUID,
    ) -> APIKey | None:
        return self.db.get(APIKey, api_key_id)

    def get_by_key_id(
        self,
        key_id: str,
    ) -> APIKey | None:
        statement = select(APIKey).where(APIKey.key_id == key_id)

        return self.db.scalar(statement)

    def create(self, api_key: APIKey) -> APIKey:
        self.db.add(api_key)
        self.db.flush()
        self.db.refresh(api_key)

        return api_key

    def revoke(
        self,
        api_key: APIKey,
        revoked_at: datetime,
    ) -> APIKey:
        api_key.is_active = False
        api_key.revoked_at = revoked_at

        self.db.flush()
        self.db.refresh(api_key)

        return api_key

    def update_last_used(
        self,
        api_key: APIKey,
        used_at: datetime,
    ) -> APIKey:
        api_key.last_used_at = used_at

        self.db.flush()

        return api_key
