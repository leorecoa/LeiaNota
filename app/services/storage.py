import io
import logging
import re
from pathlib import PurePath
from urllib.parse import urlparse
from uuid import uuid4

import boto3
from anyio import to_thread
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import normalize_storage_endpoint, settings


logger = logging.getLogger("rag_resover")

SAFE_OBJECT_RE = re.compile(r"[^A-Za-z0-9._-]+")


def build_safe_object_name(file_name: str) -> str:
    original_name = PurePath(file_name).name.strip()
    safe_name = SAFE_OBJECT_RE.sub("_", original_name) or "document"
    return f"{uuid4().hex}_{safe_name}"


def parse_storage_path(storage_path: str) -> tuple[str, str]:
    if not storage_path.startswith("s3://"):
        raise ValueError(f"Caminho de storage invalido: {storage_path}")

    path = storage_path.removeprefix("s3://")
    bucket, separator, object_name = path.partition("/")
    if not bucket or not separator or not object_name:
        raise ValueError(f"Caminho de storage invalido: {storage_path}")
    return bucket, object_name


class StorageService:
    """S3 client for local MinIO and Supabase Storage alike.

    boto3 takes the full ``endpoint_url``, so a path prefix such as
    Supabase's ``/storage/v1/s3`` is preserved and signed into every
    request; the previous MinIO client accepted only ``host[:port]`` and
    forced the path to be dropped, which Supabase answers with
    ``404 Invalid Storage request``. Path-style addressing is required by
    Supabase (buckets live under the project hostname, not in a
    per-bucket subdomain) and works unchanged against local MinIO.
    """

    def __init__(self):
        # Settings already normalizes the pasted endpoint; repeating it here
        # keeps the client safe if the setting is ever replaced at runtime.
        endpoint, _secure = normalize_storage_endpoint(
            settings.STORAGE_ENDPOINT, settings.STORAGE_SECURE
        )
        self.endpoint_url = endpoint
        self.region = settings.STORAGE_REGION.strip() or "us-east-1"
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=settings.STORAGE_ACCESS_KEY,
            aws_secret_access_key=settings.STORAGE_SECRET_KEY.get_secret_value(),
            region_name=self.region,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                connect_timeout=settings.STORAGE_CONNECT_TIMEOUT_SECONDS,
                read_timeout=settings.STORAGE_READ_TIMEOUT_SECONDS,
                # botocore counts the first attempt; the setting counts
                # retries after it, as the previous client did.
                retries={
                    "max_attempts": settings.STORAGE_MAX_RETRIES + 1,
                    "mode": "standard",
                },
            ),
        )

    async def ensure_bucket_exists(self):
        await to_thread.run_sync(self._sync_ensure_bucket)

    async def is_available(self) -> bool:
        return await to_thread.run_sync(self._sync_bucket_exists)

    def _sync_bucket_exists(self) -> bool:
        try:
            self.client.head_bucket(Bucket=settings.STORAGE_BUCKET_NAME)
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", ""))
            if code in {"404", "NoSuchBucket", "NotFound"}:
                return False
            if code in {"403", "AccessDenied"}:
                # The bucket exists; the credentials just cannot head it.
                # Trying to create it would fail louder than reporting it.
                return True
            raise
        return True

    @property
    def _externally_managed_bucket(self) -> bool:
        host = urlparse(self.endpoint_url).hostname or ""
        return host.endswith(".supabase.co")

    def _sync_ensure_bucket(self):
        if self._externally_managed_bucket:
            # Supabase buckets are created in its dashboard, not through
            # the S3 protocol: HeadBucket answers 404 for the existing
            # bucket and CreateBucket answers 404 Not Found, which used
            # to crash startup in a loop. Treat the bucket as externally
            # managed, warn, and let a real upload prove access instead.
            try:
                self.client.head_bucket(Bucket=settings.STORAGE_BUCKET_NAME)
            except (ClientError, BotoCoreError) as exc:
                logger.warning(
                    "Bucket %s gerenciado externamente (Supabase); "
                    "verificacao inicial nao confirmou acesso (%s). "
                    "Seguindo a inicializacao; o upload real prova o acesso.",
                    settings.STORAGE_BUCKET_NAME,
                    exc.__class__.__name__,
                )
            return
        if self._sync_bucket_exists():
            return
        params = {"Bucket": settings.STORAGE_BUCKET_NAME}
        if self.region != "us-east-1":
            # AWS S3 requires the location constraint outside us-east-1;
            # local MinIO runs in us-east-1 and never reaches this.
            params["CreateBucketConfiguration"] = {
                "LocationConstraint": self.region
            }
        self.client.create_bucket(**params)

    async def upload_file(self, file_name: str, file_data: bytes, content_type: str):
        object_name = build_safe_object_name(file_name)

        def _sync_upload():
            return self.client.put_object(
                Bucket=settings.STORAGE_BUCKET_NAME,
                Key=object_name,
                Body=io.BytesIO(file_data),
                ContentLength=len(file_data),
                ContentType=content_type,
            )

        await to_thread.run_sync(_sync_upload)
        return f"s3://{settings.STORAGE_BUCKET_NAME}/{object_name}"

    async def download_file(self, storage_path: str) -> bytes:
        bucket, object_name = parse_storage_path(storage_path)

        def _sync_download():
            response = self.client.get_object(Bucket=bucket, Key=object_name)
            body = response["Body"]
            try:
                return body.read()
            finally:
                body.close()

        return await to_thread.run_sync(_sync_download)


storage_service = StorageService()
