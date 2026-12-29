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


def test_database_url_with_asyncpg_driver_is_kept():
    settings = Settings(
        DATABASE_URL="postgresql+asyncpg://user:pass@host.example:5432/postgres"
    )

    assert str(settings.DATABASE_URL).startswith("postgresql+asyncpg://")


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
