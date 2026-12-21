from enum import StrEnum


class APIKeyScope(StrEnum):
    PROJECT_READ = "project:read"
    INTEGRATIONS_READ = "integrations:read"
    AUTOMATIONS_READ = "automations:read"
    AUTOMATIONS_EXECUTE = "automations:execute"
