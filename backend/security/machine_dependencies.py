from typing import Annotated
from uuid import UUID

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader

from backend.models.api_key import APIKey
from backend.security.dependencies import DatabaseSession
from backend.security.scopes import APIKeyScope
from backend.services.api_key_service import APIKeyService

api_key_header = APIKeyHeader(
    name="X-API-Key",
    scheme_name="MachineAPIKey",
    description="API Key para aplicaciones externas",
    auto_error=False,
)

RawAPIKey = Annotated[
    str | None,
    Security(api_key_header),
]


def require_project_read_key(
    project_id: UUID,
    raw_key: RawAPIKey,
    db: DatabaseSession,
) -> APIKey:
    service = APIKeyService(db)

    if not raw_key:
        raise service.invalid_key_exception()

    return service.authorize_api_key(
        raw_key,
        project_id,
        APIKeyScope.PROJECT_READ,
    )


ProjectReadAPIKey = Annotated[
    APIKey,
    Depends(require_project_read_key),
]
