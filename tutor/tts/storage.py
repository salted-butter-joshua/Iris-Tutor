"""
音频存储 —— S3/MinIO 为主,可选本地目录。
实现 base.AudioStorage。未配置时 build_storage() 返回 None,触发降级。
"""
from __future__ import annotations

import os
from typing import Optional

from .. import config


class S3Storage:
    """S3 / MinIO 对象存储。put 后返回可被前端 GET 的 URL。"""

    name = "s3"

    def __init__(self, endpoint, bucket, access_key, secret_key, public_url=None, region=None):
        import boto3  # 惰性导入:没装 boto3 时不影响其他降级路径
        from botocore.config import Config as BotoConfig

        self.bucket = bucket
        self.public_url = (public_url or f"{endpoint.rstrip('/')}/{bucket}").rstrip("/")
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region or "us-east-1",
            config=BotoConfig(signature_version="s3v4"),
        )
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except Exception:
            try:
                self.client.create_bucket(Bucket=self.bucket)
            except Exception:
                pass  # 已存在或权限问题,put 时再暴露

    def url_if_exists(self, key: str) -> Optional[str]:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return f"{self.public_url}/{key}"
        except Exception:
            return None

    def put(self, key: str, data: bytes, *, mime: str) -> str:
        kwargs = dict(Bucket=self.bucket, Key=key, Body=data, ContentType=mime)
        try:
            # AWS S3:object ACL 直接生效
            self.client.put_object(ACL="public-read", **kwargs)
        except Exception:
            # MinIO:部分配置不支持 object ACL,改靠 bucket 的 anonymous download policy
            self.client.put_object(**kwargs)
        return f"{self.public_url}/{key}"


class LocalStorage:
    """本地目录兜底(由 FastAPI StaticFiles 暴露 /media)。开发期无 MinIO 时可用。"""

    name = "local"

    def __init__(self, directory: str, public_prefix: str = "/media"):
        self.dir = directory
        self.public_prefix = public_prefix.rstrip("/")
        os.makedirs(self.dir, exist_ok=True)

    def url_if_exists(self, key: str) -> Optional[str]:
        path = os.path.join(self.dir, key)
        return f"{self.public_prefix}/{key}" if os.path.exists(path) else None

    def put(self, key: str, data: bytes, *, mime: str) -> str:
        path = os.path.join(self.dir, key)
        os.makedirs(os.path.dirname(path) or self.dir, exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return f"{self.public_prefix}/{key}"


def build_storage():
    """按配置选存储:优先 S3/MinIO,其次本地目录;都没配置返回 None。"""
    if config.S3_ENDPOINT and config.S3_ACCESS_KEY and config.S3_SECRET_KEY:
        try:
            return S3Storage(
                endpoint=config.S3_ENDPOINT, bucket=config.S3_BUCKET,
                access_key=config.S3_ACCESS_KEY, secret_key=config.S3_SECRET_KEY,
                public_url=config.S3_PUBLIC_URL, region=config.S3_REGION,
            )
        except Exception:
            return None
    if config.AUDIO_DIR:
        return LocalStorage(config.AUDIO_DIR)
    return None
