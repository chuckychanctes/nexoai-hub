from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class VoiceProviderConfig:
    provider: str
    api_key: str
    base_url: str = ""
    timeout_seconds: int = 30


class VoiceClient:
    """Cliente HTTP para servicios de transcripcion (STT) y texto a voz (TTS)."""

    def synthesize_speech(
        self,
        config: VoiceProviderConfig,
        *,
        text: str,
        voice: str = "alloy",
        output_format: str = "mp3",
    ) -> bytes:
        provider = config.provider.lower()
        with httpx.Client(timeout=config.timeout_seconds) as client:
            if provider == "openai_whisper":
                base = config.base_url.rstrip("/") or "https://api.openai.com"
                res = client.post(
                    f"{base}/v1/audio/speech",
                    headers={
                        "Authorization": f"Bearer {config.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "gpt-4o-mini-tts",
                        "voice": voice,
                        "input": text,
                        "response_format": output_format,
                    },
                )
                res.raise_for_status()
                return res.content

            if provider == "elevenlabs":
                base = config.base_url.rstrip("/") or "https://api.elevenlabs.io"
                res = client.post(
                    f"{base}/v1/text-to-speech/{voice}",
                    headers={
                        "xi-api-key": config.api_key,
                        "Content-Type": "application/json",
                    },
                    json={"text": text},
                )
                res.raise_for_status()
                return res.content

        raise ValueError(f"Proveedor TTS no soportado: {config.provider}")

    def transcribe_audio(
        self,
        config: VoiceProviderConfig,
        *,
        audio_bytes: bytes,
        filename: str,
        language: str = "es",
    ) -> dict:
        provider = config.provider.lower()
        if provider == "openai_whisper":
            base = config.base_url.rstrip("/") or "https://api.openai.com"
            with httpx.Client(timeout=config.timeout_seconds) as client:
                res = client.post(
                    f"{base}/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {config.api_key}"},
                    files={"file": (filename, audio_bytes)},
                    data={"model": "whisper-1", "language": language},
                )
                res.raise_for_status()
                return res.json()

        raise ValueError(f"Proveedor STT no soportado: {config.provider}")
