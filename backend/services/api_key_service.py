from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.models.api_key import APIKey
from backend.models.user import User
from backend.repositories.api_key_repository import (
    APIKeyRepository,
)
from backend.repositories.project_repository import (
    ProjectRepository,
)
from backend.repositories.user_repository import (
    UserRepository,
)
from backend.schemas.api_key import (
    APIKeyCreate,
    APIKeyCreated,
    APIKeySchema,
)
from backend.security.api_keys import (
    extract_key_id,
    generate_api_key,
    verify_api_key,
)
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)
from backend.security.scopes import APIKeyScope


def normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


class APIKeyService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = APIKeyRepository(db)

    def check_management_permission(
        self,
        project_id: UUID,
        user: User,
    ) -> None:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_API_KEYS,
        )

    def get_project_key(
        self,
        project_id: UUID,
        api_key_id: UUID,
    ) -> APIKey:
        api_key = self.repository.get_by_id(api_key_id)

        if api_key is None or api_key.project_id != project_id:
            raise NexoAIException(
                message="API Key no encontrada",
                status_code=404,
                code="API_KEY_NOT_FOUND",
            )

        return api_key

    def create_api_key(
        self,
        project_id: UUID,
        data: APIKeyCreate,
        user: User,
    ) -> APIKeyCreated:
        self.check_management_permission(
            project_id,
            user,
        )

        project = ProjectRepository(self.db).get_by_id(project_id)

        if project is None or project.status != "active":
            raise NexoAIException(
                message="Proyecto no disponible",
                status_code=403,
                code="PROJECT_INACTIVE",
            )

        raw_key, key_id, key_hash = generate_api_key()

        now = datetime.now(UTC)

        api_key = APIKey(
            name=data.name,
            key_id=key_id,
            key_hash=key_hash,
            project_id=project_id,
            created_by=user.id,
            scopes=[scope.value for scope in data.scopes],
            is_active=True,
            created_at=now,
            expires_at=now + timedelta(days=data.expires_in_days),
        )

        try:
            self.repository.create(api_key)
            self.db.commit()

        except IntegrityError:
            self.db.rollback()

            raise NexoAIException(
                message="No se pudo generar la API Key",
                status_code=409,
                code="API_KEY_CREATION_CONFLICT",
            ) from None

        result = APIKeySchema.model_validate(api_key)

        return APIKeyCreated(
            **result.model_dump(),
            api_key=raw_key,
        )

    def list_api_keys(
        self,
        project_id: UUID,
        user: User,
    ) -> list[APIKeySchema]:
        self.check_management_permission(
            project_id,
            user,
        )

        return [
            APIKeySchema.model_validate(api_key)
            for api_key in self.repository.list_by_project(project_id)
        ]

    def get_api_key(
        self,
        project_id: UUID,
        api_key_id: UUID,
        user: User,
    ) -> APIKeySchema:
        self.check_management_permission(
            project_id,
            user,
        )

        api_key = self.get_project_key(
            project_id,
            api_key_id,
        )

        return APIKeySchema.model_validate(api_key)

    def revoke_api_key(
        self,
        project_id: UUID,
        api_key_id: UUID,
        user: User,
    ) -> APIKeySchema:
        self.check_management_permission(
            project_id,
            user,
        )

        api_key = self.get_project_key(
            project_id,
            api_key_id,
        )

        if api_key.revoked_at is None:
            self.repository.revoke(
                api_key,
                datetime.now(UTC),
            )

            self.db.commit()

        return APIKeySchema.model_validate(api_key)

    @staticmethod
    def invalid_key_exception() -> NexoAIException:
        return NexoAIException(
            message="API Key no valida",
            status_code=401,
            code="INVALID_API_KEY",
        )

    def authenticate_api_key(
        self,
        raw_key: str,
    ) -> APIKey:
        key_id = extract_key_id(raw_key)

        if key_id is None:
            raise self.invalid_key_exception()

        api_key = self.repository.get_by_key_id(key_id)

        if api_key is None:
            raise self.invalid_key_exception()

        if not verify_api_key(
            raw_key,
            api_key.key_hash,
        ):
            raise self.invalid_key_exception()

        if not api_key.is_active:
            raise self.invalid_key_exception()

        if api_key.revoked_at is not None:
            raise self.invalid_key_exception()

        now = datetime.now(UTC)

        if normalize_utc(api_key.expires_at) <= now:
            raise self.invalid_key_exception()

        project = ProjectRepository(self.db).get_by_id(api_key.project_id)

        if project is None or project.status != "active":
            raise self.invalid_key_exception()

        creator = UserRepository(self.db).get_by_id(api_key.created_by)

        if creator is None or not creator.is_active:
            raise self.invalid_key_exception()

        try:
            self.check_management_permission(
                api_key.project_id,
                creator,
            )

        except NexoAIException:
            raise self.invalid_key_exception() from None

        return api_key

    def authorize_api_key(
        self,
        raw_key: str,
        project_id: UUID,
        required_scope: APIKeyScope,
    ) -> APIKey:
        api_key = self.authenticate_api_key(raw_key)

        if api_key.project_id != project_id:
            raise NexoAIException(
                message="Proyecto no encontrado",
                status_code=404,
                code="PROJECT_NOT_FOUND",
            )

        if required_scope.value not in api_key.scopes:
            raise NexoAIException(
                message="Permisos insuficientes",
                status_code=403,
                code="API_KEY_SCOPE_DENIED",
            )

        self.repository.update_last_used(
            api_key,
            datetime.now(UTC),
        )

        self.db.commit()

        return api_key
