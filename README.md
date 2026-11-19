# Lesson 1 — Scalable RAG foundation

Local development scaffold, not a production deployment. Services are bound to loopback; credentials in `.env` are development-only. The tenant header is intentionally untrusted and must be replaced by authenticated tenant context.

## Windows PowerShell

```powershell
cd scalable_rag_lesson1
Copy-Item .env.example .env
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
docker compose up -d
docker compose ps
python -m scripts.check_services
python -m scripts.create_tables
python -m pytest -q tests/test_api.py
python -m pytest -q tests/test_integration.py
python -m uvicorn app.main:app --reload --port 8000
```

Docs: http://127.0.0.1:8000/docs

## Example API

```powershell
$body = @{ external_id = "report-001"; filename = "report.pdf" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/documents -Headers @{"X-Tenant-Id"="demo-tenant"} -ContentType application/json -Body $body
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/documents -Headers @{"X-Tenant-Id"="demo-tenant"}
```

## Local dashboards
- RabbitMQ: http://localhost:15672
- MinIO: http://localhost:9001
- Qdrant: http://localhost:6333/dashboard

## Notes
- The registration endpoint creates document metadata, not file uploads or ingestion tasks.
- `create_all` is a Lesson 1 bootstrap; replace with Alembic migrations for evolving schemas.
- `.env.example` includes local-only credentials. Change them before use.
- Use `docker compose down` to stop, **not** `down -v` unless you want to delete local data.
- Existing host PostgreSQL on port 5432 is unaffected; this project uses 5433.
- Image versions are illustrative tested targets, not automatically updated; verify tags and scan images before deployment.
