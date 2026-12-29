import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_cors_origins_are_split_and_trimmed():
    settings = Settings(
        CORS_ALLOW_ORIGINS="http://localhost:3000, http://127.0.0.1:3000,,"
    )

    assert settings.cors_origins == [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


@pytest.mark.parametrize(
    "raw_url",
    [
        "postgresql://user:pass@host.example:5432/postgres",
        "postgres://user:pass@host.example:5432/postgres",
    ],
)
def test_database_url_without_driver_is_normalized_to_asyncpg(raw_url):
    settings = Settings(DATABASE_URL=raw_url)

    assert str(settings.DATABASE_URL).startswith("postgresql+asyncpg://")


@pytest.mark.parametrize(
    "raw_url",
    [
        # Pasted values that parse as a valid PostgresDsn but used to reach
        # SQLAlchemy unchanged, resolving to the missing psycopg2 driver.
        "Postgresql://user:pass@host.example:5432/postgres",
        " postgresql://user:pass@host.example:5432/postgres ",
        "postgresql+psycopg2://user:pass@host.example:5432/postgres",
        "POSTGRES+PSYCOPG2://user:pass@host.example:5432/postgres",
    ],
)
def test_database_url_pasted_variants_are_normalized_to_asyncpg(raw_url):
    settings = Settings(DATABASE_URL=raw_url)

    assert str(settings.DATABASE_URL).startswith("postgresql+asyncpg://")


@pytest.mark.parametrize(
    "raw_url",
    [
        "postgresql://user:pass@127.0.0.1:1/postgres",
        " Postgresql+psycopg2://user:pass@127.0.0.1:1/postgres ",
    ],
)
def test_alembic_env_uses_asyncpg_for_pasted_database_url(raw_url):
    # Real migrations/env.py path, online mode: with nothing listening on
    # port 1 the run must fail connecting through asyncpg, never importing
    # psycopg2. This is the exact failure seen on the public deploy.
    env = {**os.environ, "DATABASE_URL": raw_url}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )

    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "psycopg2" not in output
    assert "ConnectionRefusedError" in output


def test_database_url_with_asyncpg_driver_is_kept():
    settings = Settings(
        DATABASE_URL="postgresql+asyncpg://user:pass@host.example:5432/postgres"
    )

    assert str(settings.DATABASE_URL).startswith("postgresql+asyncpg://")


@pytest.mark.parametrize(
    ("raw_endpoint", "secure_setting", "expected_endpoint", "expected_secure"),
    [
        # Exact value pasted from the Supabase S3 panel on the public
        # deploy. The /storage/v1/s3 path is part of the endpoint:
        # dropping it made Supabase answer 404 Invalid Storage request
        # and killed startup in ensure_bucket_exists.
        (
            "https://ref.storage.supabase.co/storage/v1/s3",
            False,
            "https://ref.storage.supabase.co/storage/v1/s3",
            True,
        ),
        (
            "https://ref.storage.supabase.co/storage/v1/s3/",
            False,
            "https://ref.storage.supabase.co/storage/v1/s3",
            True,
        ),
        (
            "HTTPS://ref.storage.supabase.co/storage/v1/s3",
            False,
            "https://ref.storage.supabase.co/storage/v1/s3",
            True,
        ),
        (
            " https://ref.storage.supabase.co/storage/v1/s3 ",
            False,
            "https://ref.storage.supabase.co/storage/v1/s3",
            True,
        ),
        ("http://localhost:9000/", True, "http://localhost:9000", False),
        (
            "https://storage.example.com:8443/s3",
            False,
            "https://storage.example.com:8443/s3",
            True,
        ),
        # No scheme: the path prefix is kept and the configured
        # STORAGE_SECURE decides the scheme.
        (
            "ref.storage.supabase.co/storage/v1/s3",
            True,
            "https://ref.storage.supabase.co/storage/v1/s3",
            True,
        ),
        (
            "ref.storage.supabase.co/storage/v1/s3",
            False,
            "http://ref.storage.supabase.co/storage/v1/s3",
            False,
        ),
        # Local MinIO without a path stays path-less.
        ("localhost:9000/", False, "http://localhost:9000", False),
        ("localhost:9000", False, "http://localhost:9000", False),
        ("minio:9000", False, "http://minio:9000", False),
        # Bare Supabase storage host: the S3 path is completed, because
        # that host serves the protocol only under /storage/v1/s3.
        (
            "ref.storage.supabase.co",
            True,
            "https://ref.storage.supabase.co/storage/v1/s3",
            True,
        ),
        (
            "https://ref.storage.supabase.co",
            False,
            "https://ref.storage.supabase.co/storage/v1/s3",
            True,
        ),
        (
            "https://ref.storage.supabase.co/",
            False,
            "https://ref.storage.supabase.co/storage/v1/s3",
            True,
        ),
    ],
)
def test_storage_endpoint_pasted_variants_are_normalized(
    raw_endpoint, secure_setting, expected_endpoint, expected_secure
):
    settings = Settings(STORAGE_ENDPOINT=raw_endpoint, STORAGE_SECURE=secure_setting)

    assert settings.STORAGE_ENDPOINT == expected_endpoint
    assert settings.STORAGE_SECURE is expected_secure


def test_storage_region_defaults_to_local_and_accepts_supabase_region():
    assert Settings().STORAGE_REGION == "us-east-1"
    assert Settings(STORAGE_REGION=" sa-east-1 ").STORAGE_REGION == "sa-east-1"
    with pytest.raises(ValidationError, match="STORAGE_REGION"):
        Settings(STORAGE_REGION="  ")


def test_storage_endpoint_without_host_is_rejected():
    with pytest.raises(ValidationError, match="STORAGE_ENDPOINT"):
        Settings(STORAGE_ENDPOINT="https:///storage/v1/s3")


def test_chunk_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValidationError):
        Settings(CHUNK_SIZE=100, CHUNK_OVERLAP=100)


def test_production_cors_cannot_allow_wildcard():
    with pytest.raises(ValidationError):
        Settings(APP_ENV="production", CORS_ALLOW_ORIGINS="*")


def test_cohere_reranker_requires_api_key():
    with pytest.raises(ValidationError, match="COHERE_API_KEY"):
        Settings(RERANKER_PROVIDER="cohere", COHERE_API_KEY="")


def test_cohere_reranker_accepts_api_key_and_model():
    settings = Settings(
        RERANKER_PROVIDER="cohere",
        COHERE_API_KEY="cohere-key",
        COHERE_RERANK_MODEL="rerank-v4.0-pro",
    )

    assert settings.RERANKER_PROVIDER == "cohere"
    assert settings.COHERE_RERANK_MODEL == "rerank-v4.0-pro"


def test_production_requires_non_default_jwt_secret():
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(
            APP_ENV="production",
            ALLOW_ANONYMOUS_ACCESS=False,
            JWT_SECRET_KEY="dev-only-change-me",
        )


def test_production_disables_anonymous_access():
    with pytest.raises(ValidationError, match="ALLOW_ANONYMOUS_ACCESS"):
        Settings(
            APP_ENV="production",
            ALLOW_ANONYMOUS_ACCESS=True,
            JWT_SECRET_KEY="production-secret",
        )


def test_anonymous_access_is_disabled_by_default():
    assert Settings().ALLOW_ANONYMOUS_ACCESS is False


def test_anonymous_access_is_rejected_outside_development():
    with pytest.raises(ValidationError, match="ALLOW_ANONYMOUS_ACCESS"):
        Settings(APP_ENV="staging", ALLOW_ANONYMOUS_ACCESS=True)
