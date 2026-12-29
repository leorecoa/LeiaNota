import re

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


def test_storage_service_accepts_pasted_supabase_s3_endpoint(monkeypatch):
    # Real client construction with the exact endpoint shape pasted on the
    # public deploy; this used to die at import time with
    # "ValueError: path in endpoint is not allowed".
    monkeypatch.setattr(
        settings,
        "STORAGE_ENDPOINT",
        "https://ref.storage.supabase.co/storage/v1/s3",
    )
    monkeypatch.setattr(settings, "STORAGE_SECURE", False)

    service = StorageService()

    assert service.client._base_url.host == "ref.storage.supabase.co"
    assert service.client._base_url.is_https is True
