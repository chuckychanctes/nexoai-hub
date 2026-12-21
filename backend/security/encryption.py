import base64
import hashlib
import json

from cryptography.fernet import Fernet, InvalidToken

from backend.core.config import settings
from backend.core.exceptions import NexoAIException


def _build_fernet() -> Fernet:
    raw_secret = settings.jwt_secret_key.get_secret_value().encode("utf-8")
    digest = hashlib.sha256(b"nexoai-integrations:" + raw_secret).digest()
    fernet_key = base64.urlsafe_b64encode(digest)
    return Fernet(fernet_key)


def encrypt_secret(plaintext: str) -> str:
    """Cifra un secreto de texto plano usando Fernet."""
    return _build_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Descifra un secreto cifrado con Fernet."""
    try:
        return _build_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        raise NexoAIException(
            message="No se pudieron descifrar las credenciales de la integracion",
            status_code=500,
            code="CREDENTIAL_DECRYPTION_ERROR",
        ) from None


def encrypt_credentials(data: dict) -> str:
    """Serializa y cifra un diccionario de credenciales."""
    return encrypt_secret(json.dumps(data, ensure_ascii=False))


def decrypt_credentials(ciphertext: str) -> dict:
    """Descifra y deserializa un diccionario de credenciales."""
    return json.loads(decrypt_secret(ciphertext))
