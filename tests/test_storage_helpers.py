import asyncio
import io
import logging
import re

import pytest
from botocore.exceptions import ClientError
from pydantic import SecretStr

from app.core.config import settings
from app.services.storage import StorageService, build_safe_object_name


def test_build_safe_object_name_removes_path_and_unsafe_characters():
    object_name = build_safe_object_name("../Meu Arquivo!.txt")

    assert re.match(r"^[a-f0-9]{32}_Meu_Arquivo_.txt$", object_name)
    assert ".." not in object_name
    assert "/" not in object_name
    assert "\\" not in object_name


def test_build_safe_object_name_falls_back_for_empty_names():
    object_name = build_safe_object_name("   ")

    assert re.match(r"^[a-f0-9]{32}_document$", object_name)


def _configure(monkeypatch, endpoint, secure, region):
    monkeypatch.setattr(settings, "STORAGE_ENDPOINT", endpoint)
    monkeypatch.setattr(settings, "STORAGE_SECURE", secure)
    monkeypatch.setattr(settings, "STORAGE_REGION", region)
    monkeypatch.setattr(settings, "STORAGE_ACCESS_KEY", "fake-access-key")
    monkeypatch.setattr(settings, "STORAGE_SECRET_KEY", SecretStr("fake-secret"))
    monkeypatch.setattr(settings, "STORAGE_BUCKET_NAME", "documents")


def _capture_signed_request(service, operation):
    """Run one operation against a capture hook; no network, fake keys.

    The before-send hook sees the fully built and SigV4-signed request,
    which is exactly what Supabase rejected when the endpoint path was
    dropped: the URL must carry /storage/v1/s3 and the credential scope
    must carry the project region.
    """
    seen = {}

    def capture(request, **_kwargs):
        seen["url"] = request.url
        seen["authorization"] = request.headers.get("Authorization", b"")
        raise RuntimeError("captured")

    service.client.meta.events.register(f"before-send.s3.{operation}", capture)
    with pytest.raises(RuntimeError, match="captured"):
        service.client.head_bucket(Bucket="documents")
    if isinstance(seen["authorization"], bytes):
        seen["authorization"] = seen["authorization"].decode("utf-8")
    return seen


def test_storage_service_keeps_supabase_s3_path_and_region(monkeypatch):
    # Real client construction with the exact endpoint shape pasted on
    # the public deploy. Dropping /storage/v1/s3 made bucket_exists hit
    # the bare host and die with 404 Invalid Storage request at startup.
    _configure(
        monkeypatch,
        "https://ref.storage.supabase.co/storage/v1/s3",
        secure=False,
        region="sa-east-1",
    )

    service = StorageService()

    assert service.endpoint_url == "https://ref.storage.supabase.co/storage/v1/s3"
    assert service.client.meta.endpoint_url == service.endpoint_url
    assert service.client.meta.region_name == "sa-east-1"
    assert service.client.meta.config.s3 == {"addressing_style": "path"}
    assert service.client.meta.config.signature_version == "s3v4"

    seen = _capture_signed_request(service, "HeadBucket")
    assert seen["url"] == "https://ref.storage.supabase.co/storage/v1/s3/documents"
    assert "/sa-east-1/s3/aws4_request" in seen["authorization"]


def test_storage_service_local_minio_endpoint_stays_path_less(monkeypatch):
    _configure(monkeypatch, "localhost:9000", secure=False, region="us-east-1")

    service = StorageService()

    assert service.endpoint_url == "http://localhost:9000"
    seen = _capture_signed_request(service, "HeadBucket")
    assert seen["url"] == "http://localhost:9000/documents"
    assert "/us-east-1/s3/aws4_request" in seen["authorization"]


class _FakeS3Client:
    def __init__(self, head_error_code=None, create_error_code=None):
        self.head_error_code = head_error_code
        self.create_error_code = create_error_code
        self.created = []
        self.objects = {}

    def head_bucket(self, Bucket):
        if self.head_error_code:
            raise ClientError(
                {"Error": {"Code": self.head_error_code, "Message": "fake"}},
                "HeadBucket",
            )
        return {}

    def create_bucket(self, **params):
        self.created.append(params)
        if self.create_error_code:
            raise ClientError(
                {"Error": {"Code": self.create_error_code, "Message": "fake"}},
                "CreateBucket",
            )
        return {}

    def put_object(self, Bucket, Key, Body, ContentLength, ContentType):
        self.objects[(Bucket, Key)] = (Body.read(), ContentType)
        return {}

    def get_object(self, Bucket, Key):
        data, _content_type = self.objects[(Bucket, Key)]
        return {"Body": io.BytesIO(data)}


def _service_with_fake_client(monkeypatch, fake):
    _configure(
        monkeypatch,
        "https://ref.storage.supabase.co/storage/v1/s3",
        secure=True,
        region="sa-east-1",
    )
    service = StorageService()
    service.client = fake
    return service


def test_ensure_bucket_exists_creates_missing_local_bucket(monkeypatch):
    # Local MinIO keeps auto-creation: head 404 means truly missing.
    _configure(monkeypatch, "localhost:9000", secure=False, region="us-east-1")
    fake = _FakeS3Client(head_error_code="404")
    service = StorageService()
    service.client = fake

    asyncio.run(service.ensure_bucket_exists())

    assert fake.created == [{"Bucket": "documents"}]


@pytest.mark.parametrize("head_error_code", ["404", "403", "500"])
def test_ensure_bucket_supabase_managed_externally_never_crashes_startup(
    monkeypatch, caplog, head_error_code
):
    # The public deploy loop: the documents bucket exists (created in
    # the Supabase dashboard), HeadBucket answered 404, and the
    # CreateBucket fallback answered 404 Not Found, crashing startup.
    # Supabase buckets are externally managed: warn and continue, never
    # attempt creation; a real upload proves access afterwards.
    fake = _FakeS3Client(
        head_error_code=head_error_code, create_error_code="404"
    )
    service = _service_with_fake_client(monkeypatch, fake)

    with caplog.at_level(logging.WARNING, logger="rag_resover"):
        asyncio.run(service.ensure_bucket_exists())

    assert fake.created == []
    assert "gerenciado externamente" in caplog.text


def test_ensure_bucket_exists_keeps_existing_bucket(monkeypatch):
    fake = _FakeS3Client()
    service = _service_with_fake_client(monkeypatch, fake)

    asyncio.run(service.ensure_bucket_exists())

    assert fake.created == []
    assert asyncio.run(service.is_available()) is True


def test_bucket_exists_treats_forbidden_as_existing(monkeypatch):
    fake = _FakeS3Client(head_error_code="403")
    service = _service_with_fake_client(monkeypatch, fake)

    assert asyncio.run(service.is_available()) is True
    asyncio.run(service.ensure_bucket_exists())
    assert fake.created == []


def test_upload_and_download_round_trip(monkeypatch):
    fake = _FakeS3Client()
    service = _service_with_fake_client(monkeypatch, fake)

    storage_path = asyncio.run(
        service.upload_file("nota.pdf", b"%PDF-fake", "application/pdf")
    )
    assert storage_path.startswith("s3://documents/")
    assert asyncio.run(service.download_file(storage_path)) == b"%PDF-fake"
