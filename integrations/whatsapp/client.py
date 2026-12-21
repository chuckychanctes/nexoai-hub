import hashlib
import hmac
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class WhatsAppConfig:
    phone_number_id: str
    access_token: str
    api_version: str = "v21.0"
    timeout_seconds: int = 15


def verify_webhook_signature(
    raw_body: bytes,
    signature_header: str | None,
    app_secret: str,
) -> bool:
    """Valida la firma X-Hub-Signature-256 enviada por Meta."""
    if not signature_header or not app_secret:
        return False

    if not signature_header.startswith("sha256="):
        return False

    expected = hmac.new(
        app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    received = signature_header.removeprefix("sha256=")
    return hmac.compare_digest(expected, received)


def parse_incoming_messages(payload: dict) -> list[dict]:
    """Extrae mensajes entrantes desde un evento webhook de WhatsApp Cloud API."""
    extracted: list[dict] = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                msg_type = msg.get("type", "unknown")
                text_body = (
                    msg.get("text", {}).get("body")
                    if msg_type == "text"
                    else None
                )
                extracted.append(
                    {
                        "id": msg.get("id"),
                        "from": msg.get("from"),
                        "timestamp": msg.get("timestamp"),
                        "type": msg_type,
                        "text": text_body,
                    }
                )

    return extracted


class WhatsAppClient:
    """Cliente HTTP para WhatsApp Business Cloud API."""

    def _post_message(self, config: WhatsAppConfig, body: dict) -> dict:
        url = (
            f"https://graph.facebook.com/{config.api_version}/"
            f"{config.phone_number_id}/messages"
        )
        headers = {
            "Authorization": f"Bearer {config.access_token}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=config.timeout_seconds) as client:
            response = client.post(url, json=body, headers=headers)
            response.raise_for_status()
            return response.json()

    def send_text_message(
        self,
        config: WhatsAppConfig,
        to: str,
        text: str,
        preview_url: bool = False,
    ) -> dict:
        return self._post_message(
            config,
            {
                "messaging_product": "whatsapp",
                "to": to,
                "type": "text",
                "text": {
                    "preview_url": preview_url,
                    "body": text,
                },
            },
        )

    def send_template_message(
        self,
        config: WhatsAppConfig,
        to: str,
        template_name: str,
        language_code: str = "es",
        components: list[dict] | None = None,
    ) -> dict:
        template_payload: dict = {
            "name": template_name,
            "language": {"code": language_code},
        }
        if components:
            template_payload["components"] = components

        return self._post_message(
            config,
            {
                "messaging_product": "whatsapp",
                "to": to,
                "type": "template",
                "template": template_payload,
            },
        )
