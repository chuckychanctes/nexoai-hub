from uuid import UUID

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_request_id():
    response = client.get("/health")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers

    UUID(response.headers["X-Request-ID"])


def test_process_time():
    response = client.get("/health")

    assert "X-Process-Time" in response.headers

    duration = response.headers["X-Process-Time"]

    assert duration.endswith("ms")
    assert float(duration[:-2]) >= 0


def test_request_id_unico():
    first = client.get("/health")
    second = client.get("/health")

    assert first.headers["X-Request-ID"] != second.headers["X-Request-ID"]
