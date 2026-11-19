import uuid
from fastapi.testclient import TestClient
from app.main import app

def test_database_and_registration():
    tenant = "test-" + uuid.uuid4().hex
    headers = {"X-Tenant-Id": tenant}
    external_id = "doc-" + uuid.uuid4().hex
    with TestClient(app) as client:
        assert client.get("/health/ready").status_code == 200
        payload = {"external_id": external_id, "filename": "report.pdf"}
        first = client.post("/api/v1/documents", json=payload, headers=headers)
        assert first.status_code == 201, first.text
        second = client.post("/api/v1/documents", json=payload, headers=headers)
        assert second.status_code == 201
        assert first.json()["id"] == second.json()["id"]
        listed = client.get("/api/v1/documents", headers=headers)
        assert listed.status_code == 200
        assert any(x["id"] == first.json()["id"] for x in listed.json())
