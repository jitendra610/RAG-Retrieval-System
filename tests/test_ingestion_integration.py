"""Requires running PostgreSQL and MinIO; tests use unique document IDs."""
from io import BytesIO
from uuid import uuid4
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_upload_versioning():
    doc_id = "lesson2-" + uuid4().hex
    headers = {"X-Tenant-Id": "lesson2-tests"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        async def upload(payload):
            return await client.post("/api/v1/ingestion/upload", headers=headers,
                data={"external_id": doc_id},
                files={"file": ("policy.txt", payload, "text/plain")})
        first = await upload(b"Policy v1")
        assert first.status_code == 200, first.text
        assert first.json()["action"] == "created"
        repeat = await upload(b"Policy v1")
        assert repeat.status_code == 200, repeat.text
        assert repeat.json()["action"] == "unchanged"
        modified = await upload(b"Policy v2")
        assert modified.status_code == 200, modified.text
        assert modified.json()["action"] == "updated"
        assert modified.json()["version"] == 2
