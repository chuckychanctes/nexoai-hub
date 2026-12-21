import re
from dataclasses import dataclass

import httpx

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass(frozen=True)
class AIProviderConfig:
    provider: str
    model: str
    api_key: str = ""
    base_url: str = ""
    timeout_seconds: int = 30


def sanitize_prompt_input(text: str, max_length: int = 12000) -> str:
    """Limpia caracteres de control y limita el tamano de entrada del usuario."""
    cleaned = _CONTROL_CHARS_RE.sub("", text).strip()
    return cleaned[:max_length]


class AIClient:
    """Cliente HTTP agnostico para OpenAI, Anthropic, Gemini y Ollama."""

    def _post_json(
        self,
        url: str,
        *,
        headers: dict[str, str],
        json_body: dict,
        timeout_seconds: int,
    ) -> dict:
        with httpx.Client(timeout=timeout_seconds) as client:
            response = client.post(url, headers=headers, json=json_body)
            response.raise_for_status()
            return response.json()

    def generate(
        self,
        config: AIProviderConfig,
        *,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.4,
        max_tokens: int = 1024,
    ) -> dict:
        safe_prompt = sanitize_prompt_input(prompt)
        safe_system = sanitize_prompt_input(system_prompt, max_length=4000)
        provider = config.provider.lower()

        if provider == "openai":
            base = config.base_url.rstrip("/") or "https://api.openai.com"
            messages = []
            if safe_system:
                messages.append({"role": "system", "content": safe_system})
            messages.append({"role": "user", "content": safe_prompt})
            raw = self._post_json(
                f"{base}/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {config.api_key}",
                    "Content-Type": "application/json",
                },
                json_body={
                    "model": config.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
                timeout_seconds=config.timeout_seconds,
            )
            content = raw["choices"][0]["message"]["content"]
            return {"content": content, "usage": raw.get("usage", {})}

        if provider == "anthropic":
            base = config.base_url.rstrip("/") or "https://api.anthropic.com"
            body: dict = {
                "model": config.model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": [{"role": "user", "content": safe_prompt}],
            }
            if safe_system:
                body["system"] = safe_system
            raw = self._post_json(
                f"{base}/v1/messages",
                headers={
                    "x-api-key": config.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json_body=body,
                timeout_seconds=config.timeout_seconds,
            )
            content = raw["content"][0]["text"]
            return {"content": content, "usage": raw.get("usage", {})}

        if provider == "gemini":
            base = (
                config.base_url.rstrip("/")
                or "https://generativelanguage.googleapis.com"
            )
            body = {
                "contents": [{"parts": [{"text": safe_prompt}]}],
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                },
            }
            if safe_system:
                body["systemInstruction"] = {"parts": [{"text": safe_system}]}
            raw = self._post_json(
                f"{base}/v1beta/models/{config.model}:generateContent",
                headers={
                    "x-goog-api-key": config.api_key,
                    "Content-Type": "application/json",
                },
                json_body=body,
                timeout_seconds=config.timeout_seconds,
            )
            content = raw["candidates"][0]["content"]["parts"][0]["text"]
            return {"content": content, "usage": raw.get("usageMetadata", {})}

        if provider == "ollama":
            base = config.base_url.rstrip("/") or "http://127.0.0.1:11434"
            messages = []
            if safe_system:
                messages.append({"role": "system", "content": safe_system})
            messages.append({"role": "user", "content": safe_prompt})
            raw = self._post_json(
                f"{base}/api/chat",
                headers={"Content-Type": "application/json"},
                json_body={
                    "model": config.model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens,
                    },
                },
                timeout_seconds=config.timeout_seconds,
            )
            content = raw["message"]["content"]
            return {"content": content, "usage": {}}

        raise ValueError(f"Proveedor de IA no soportado: {config.provider}")
