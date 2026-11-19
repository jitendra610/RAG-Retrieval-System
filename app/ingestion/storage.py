"""S3-compatible object storage adapter."""
from io import BytesIO
from minio import Minio
from app.core.config import get_settings

def client() -> Minio:
    cfg = get_settings()
    return Minio(cfg.minio_endpoint, access_key=cfg.minio_access_key,
                 secret_key=cfg.minio_secret_key, secure=False)

def upload_bytes(key: str, content: bytes, content_type: str) -> None:
    cfg = get_settings()
    mc = client()
    if not mc.bucket_exists(cfg.minio_bucket):
        mc.make_bucket(cfg.minio_bucket)
    mc.put_object(cfg.minio_bucket, key, BytesIO(content), len(content),
                  content_type=content_type or "application/octet-stream")

def delete_object(key: str) -> None:
    cfg = get_settings()
    client().remove_object(cfg.minio_bucket, key)
