from fastapi.testclient import TestClient
from app.main import app

def test_liveness():
    with TestClient(app) as client:
        r = client.get("/health/live")
        assert r.status_code == 200
        assert r.json() == {"status": "alive"}

def test_registration_requires_tenant_header():
    with TestClient(app) as client:
        r = client.post("/api/v1/documents", json={"external_id": "a", "filename": "a.pdf"})
        assert r.status_code == 422
