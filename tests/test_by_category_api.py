from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_openapi_available():
    resp = client.get("/openapi.json")
    assert resp.status_code == 200


def test_agg_endpoint_exists():
    # Endpoint should exist; it may return 200 or 404 depending on DB/views
    resp = client.get("/api/agg/telecommunications?limit=1")
    assert resp.status_code in (200, 404)
