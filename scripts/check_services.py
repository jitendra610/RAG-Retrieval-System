import asyncio
import aio_pika
import httpx
from minio import Minio
from sqlalchemy import text
from app.core.config import get_settings
from app.db.session import engine

async def main():
    cfg = get_settings()
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    print("PostgreSQL: OK")
    conn = await aio_pika.connect_robust(cfg.rabbitmq_url, timeout=10)
    await conn.close()
    print("RabbitMQ: OK")
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f"{cfg.qdrant_url}/healthz")
        response.raise_for_status()
    print("Qdrant: OK")
    def check_minio():
        client = Minio(cfg.minio_endpoint, access_key=cfg.minio_access_key,
                       secret_key=cfg.minio_secret_key, secure=False)
        if not client.bucket_exists(cfg.minio_bucket):
            client.make_bucket(cfg.minio_bucket)
        return client.bucket_exists(cfg.minio_bucket)
    assert await asyncio.to_thread(check_minio)
    print("MinIO: OK; bucket:", cfg.minio_bucket)
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
