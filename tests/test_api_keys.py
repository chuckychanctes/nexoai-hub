from sqlalchemy import inspect

from backend.security.api_keys import (
    extract_key_id,
    generate_api_key,
    hash_api_key,
    verify_api_key,
)


def test_tabla_api_keys(test_engine):
    inspector = inspect(test_engine)

    assert "api_keys" in inspector.get_table_names()


def test_generar_api_key():
    raw_key, key_id, key_hash = generate_api_key()

    assert raw_key.startswith("nxh_")
    assert len(key_id) == 16
    assert len(key_hash) == 64


def test_api_keys_diferentes():
    key1, id1, hash1 = generate_api_key()
    key2, id2, hash2 = generate_api_key()

    assert key1 != key2
    assert id1 != id2
    assert hash1 != hash2


def test_hash_api_key():
    raw_key, _, key_hash = generate_api_key()

    assert hash_api_key(raw_key) == key_hash
    assert raw_key != key_hash


def test_verificar_api_key_correcta():
    raw_key, _, key_hash = generate_api_key()

    assert verify_api_key(raw_key, key_hash)


def test_verificar_api_key_incorrecta():
    _, _, key_hash = generate_api_key()
    other_key, _, _ = generate_api_key()

    assert not verify_api_key(
        other_key,
        key_hash,
    )


def test_extraer_key_id():
    raw_key, key_id, _ = generate_api_key()

    assert extract_key_id(raw_key) == key_id


def test_prefijo_invalido():
    raw_key, _, _ = generate_api_key()

    invalid_key = raw_key.replace(
        "nxh_",
        "invalid_",
        1,
    )

    assert extract_key_id(invalid_key) is None


def test_formato_invalido():
    assert extract_key_id("clave-invalida") is None


def test_clave_vacia():
    assert extract_key_id("") is None


def test_identificador_invalido():
    assert extract_key_id("nxh_123_secreto") is None


def test_clave_demasiado_larga():
    assert extract_key_id("x" * 129) is None
