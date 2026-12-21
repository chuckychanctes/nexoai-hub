import hashlib
import hmac
import re
import secrets

API_KEY_PREFIX = "nxh"
API_KEY_LENGTH = 64

API_KEY_PATTERN = re.compile(r"nxh_([0-9a-f]{16})_([A-Za-z0-9_-]{43})")


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def generate_api_key() -> tuple[str, str, str]:
    key_id = secrets.token_hex(8)
    secret = secrets.token_urlsafe(32)

    raw_key = f"{API_KEY_PREFIX}_{key_id}_{secret}"

    key_hash = hash_api_key(raw_key)

    return raw_key, key_id, key_hash


def verify_api_key(
    raw_key: str,
    stored_hash: str,
) -> bool:
    calculated_hash = hash_api_key(raw_key)

    return hmac.compare_digest(
        calculated_hash,
        stored_hash,
    )


def extract_key_id(raw_key: str) -> str | None:
    if not isinstance(raw_key, str):
        return None

    if len(raw_key) != API_KEY_LENGTH:
        return None

    match = API_KEY_PATTERN.fullmatch(raw_key)

    if match is None:
        return None

    return match.group(1)
