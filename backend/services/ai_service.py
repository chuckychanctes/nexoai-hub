from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.core.logging import logger
from backend.models.integration import Integration
from backend.models.user import User
from backend.repositories.integration_repository import IntegrationRepository
from backend.schemas.ai import (
    AIGenerateRequest,
    AIIntegrationCreate,
    AIIntegrationSchema,
)
from backend.security.encryption import decrypt_credentials, encrypt_credentials
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)
from integrations.ai import (
    AIClient,
    AIProviderConfig,
    get_agent_prompt,
    list_agents,
)

AI_PROVIDER = "ai_llm"


def _to_ai_schema(integration: Integration) -> AIIntegrationSchema:
    cfg = integration.config
    return AIIntegrationSchema(
        id=integration.id,
        project_id=integration.project_id,
        provider=integration.provider,
        ai_provider=cfg["ai_provider"],
        name=integration.name,
        model=cfg["model"],
        base_url=cfg.get("base_url", ""),
        max_tokens_limit=int(cfg.get("max_tokens_limit", 2048)),
        has_api_key=bool(cfg.get("has_api_key", False)),
        is_active=integration.is_active,
        created_at=integration.created_at,
        updated_at=integration.updated_at,
    )


class AIService:
    def __init__(self, db: Session, client: AIClient | None = None):
        self.db = db
        self.repository = IntegrationRepository(db)
        self.client = client or AIClient()

    def configure_ai(
        self,
        project_id: UUID,
        data: AIIntegrationCreate,
        user: User,
    ) -> AIIntegrationSchema:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_INTEGRATIONS,
        )

        if data.provider != "ollama" and not data.api_key:
            raise NexoAIException(
                message="Se requiere api_key para proveedores externos",
                status_code=400,
                code="AI_API_KEY_REQUIRED",
            )

        integration = Integration(
            project_id=project_id,
            provider=AI_PROVIDER,
            name=data.name,
            config={
                "ai_provider": data.provider,
                "model": data.model,
                "base_url": data.base_url,
                "max_tokens_limit": data.max_tokens_limit,
                "has_api_key": bool(data.api_key),
            },
            encrypted_credentials=encrypt_credentials({"api_key": data.api_key}),
            is_active=True,
        )

        self.repository.create(integration)
        self.db.commit()
        return _to_ai_schema(integration)

    def list_ai_integrations(
        self,
        project_id: UUID,
        user: User,
    ) -> list[AIIntegrationSchema]:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )

        items = self.repository.list_by_project(project_id, provider=AI_PROVIDER)
        return [_to_ai_schema(item) for item in items]

    def list_available_agents(self) -> list[dict[str, str]]:
        return list_agents()

    def delete_ai_integration(
        self,
        project_id: UUID,
        integration_id: UUID,
        user: User,
    ) -> None:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_INTEGRATIONS,
        )

        integration = self.repository.get_by_id(integration_id)
        if (
            integration is None
            or integration.project_id != project_id
            or integration.provider != AI_PROVIDER
        ):
            raise NexoAIException(
                message="Integracion de IA no encontrada",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        self.repository.delete(integration)
        self.db.commit()

    def _get_active_config(
        self,
        project_id: UUID,
        integration_id: UUID,
    ) -> tuple[Integration, AIProviderConfig]:
        integration = self.repository.get_by_id(integration_id)
        if (
            integration is None
            or integration.project_id != project_id
            or integration.provider != AI_PROVIDER
            or not integration.is_active
        ):
            raise NexoAIException(
                message="Integracion de IA no disponible",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        creds = decrypt_credentials(integration.encrypted_credentials)
        cfg = integration.config
        provider_config = AIProviderConfig(
            provider=cfg["ai_provider"],
            model=cfg["model"],
            api_key=creds.get("api_key", ""),
            base_url=cfg.get("base_url", ""),
        )
        return integration, provider_config

    def _invoke_provider(
        self,
        integration: Integration,
        config: AIProviderConfig,
        *,
        prompt: str,
        system_prompt: str,
        temperature: float,
        requested_max_tokens: int,
    ) -> dict:
        max_limit = int(integration.config.get("max_tokens_limit", 2048))
        effective_max_tokens = min(requested_max_tokens, max_limit)
        result = self.client.generate(
            config,
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=effective_max_tokens,
        )
        return {
            "provider": config.provider,
            "model": config.model,
            "integration_id": str(integration.id),
            "content": result["content"],
            "usage": result.get("usage", {}),
            "max_tokens_applied": effective_max_tokens,
        }

    def generate(
        self,
        project_id: UUID,
        data: AIGenerateRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        system_parts = []
        if data.agent_role:
            agent_prompt = get_agent_prompt(data.agent_role)
            if agent_prompt is None:
                raise NexoAIException(
                    message="Agente no encontrado",
                    status_code=404,
                    code="AGENT_NOT_FOUND",
                )
            system_parts.append(agent_prompt)
        if data.system_prompt:
            system_parts.append(data.system_prompt)
        combined_system = "\n".join(system_parts)

        primary_int, primary_cfg = self._get_active_config(
            project_id,
            data.integration_id,
        )

        try:
            response = self._invoke_provider(
                primary_int,
                primary_cfg,
                prompt=data.prompt,
                system_prompt=combined_system,
                temperature=data.temperature,
                requested_max_tokens=data.max_tokens,
            )
            response["used_fallback"] = False
            return response
        except (httpx.HTTPError, KeyError, IndexError) as exc:
            logger.warning(
                "Fallo proveedor IA principal %s en proyecto %s: %s",
                primary_cfg.provider,
                project_id,
                type(exc).__name__,
            )
            if not data.fallback_integration_id:
                raise NexoAIException(
                    message="No se pudo generar respuesta con el proveedor de IA",
                    status_code=502,
                    code="AI_GENERATION_FAILED",
                ) from None

        fallback_int, fallback_cfg = self._get_active_config(
            project_id,
            data.fallback_integration_id,
        )
        try:
            response = self._invoke_provider(
                fallback_int,
                fallback_cfg,
                prompt=data.prompt,
                system_prompt=combined_system,
                temperature=data.temperature,
                requested_max_tokens=data.max_tokens,
            )
            response["used_fallback"] = True
            return response
        except (httpx.HTTPError, KeyError, IndexError) as exc:
            logger.error(
                "Fallo proveedor IA fallback %s en proyecto %s: %s",
                fallback_cfg.provider,
                project_id,
                type(exc).__name__,
            )
            raise NexoAIException(
                message="Fallaron los proveedores de IA principal y respaldo",
                status_code=502,
                code="AI_GENERATION_FAILED",
            ) from None
