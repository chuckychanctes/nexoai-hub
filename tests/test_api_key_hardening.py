import pytest

from backend.security.api_keys import (
    extract_key_id,
    generate_api_key,
)


def test_formato_longitud_exacta():
    raw_key, key_id, key_hash = generate_api_key()

    assert len(raw_key) == 64
    assert len(key_id) == 16
    assert len(key_hash) == 64


def test_formato_clave_generada_valida():
    raw_key, key_id, _ = generate_api_key()

    assert extract_key_id(raw_key) == key_id


def test_formato_secreto_corto():
    raw_key, _, _ = generate_api_key()

    assert extract_key_id(raw_key[:-1]) is None


def test_formato_secreto_largo():
    raw_key, _, _ = generate_api_key()

    assert extract_key_id(raw_key + "x") is None


def test_formato_espacio_en_secreto():
    raw_key, _, _ = generate_api_key()

    invalid_key = raw_key[:-1] + " "

    assert extract_key_id(invalid_key) is None


def test_formato_unicode():
    raw_key, _, _ = generate_api_key()

    invalid_key = raw_key[:-1] + "ñ"

    assert extract_key_id(invalid_key) is None


def test_formato_caracter_no_permitido():
    raw_key, _, _ = generate_api_key()

    invalid_key = raw_key[:-1] + "!"

    assert extract_key_id(invalid_key) is None


def test_formato_salto_de_linea():
    raw_key, _, _ = generate_api_key()

    invalid_key = raw_key[:-1] + "\n"

    assert extract_key_id(invalid_key) is None


def test_formato_identificador_mayusculas():
    invalid_key = "nxh_" + "A" * 16 + "_" + "a" * 43

    assert extract_key_id(invalid_key) is None


@pytest.mark.parametrize(
    "invalid_key",
    [None, 123, [], {}],
)
def test_formato_tipo_invalido(invalid_key):
    assert extract_key_id(invalid_key) is None
