from uuid import uuid4

import boto3

from app.core.config import settings


def get_storage_client():
    return boto3.client(
        "s3",
        endpoint_url=f"http://{settings.minio_endpoint}",
        aws_access_key_id=settings.minio_access_key,
        aws_secret_access_key=settings.minio_secret_key,
    )


def object_key(filename: str) -> str:
    safe_name = filename.replace("\\", "/").split("/")[-1]
    return f"uploads/{uuid4()}-{safe_name}"
