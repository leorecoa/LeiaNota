import logging
import warnings
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.core.app import create_app
from app.db.session import get_db_session


warnings.filterwarnings(
    "ignore",
    message="Using `httpx` with `starlette.testclient` is deprecated.*",
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("rag_resover").setLevel(logging.WARNING)


async def override_db_session():
    yield object()


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    from app.api.dependencies.rate_limit import rate_limiter

    rate_limiter.reset()
    yield
    rate_limiter.reset()


@pytest.fixture(autouse=True)
def anonymous_access_for_tests(monkeypatch):
    # Route tests exercise tenant isolation through the header in explicit
    # development mode; production defaults keep anonymous access disabled.
    monkeypatch.setattr(
        "app.api.dependencies.auth.settings.ALLOW_ANONYMOUS_ACCESS", True
    )


@pytest.fixture
def app(monkeypatch):
    storage_service = AsyncMock()
    storage_service.ensure_bucket_exists.return_value = None
    monkeypatch.setattr("app.core.lifespan.storage_service", storage_service)

    application = create_app()
    yield application
    application.dependency_overrides.clear()


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client_with_fake_db(app):
    app.dependency_overrides[get_db_session] = override_db_session
    with TestClient(app) as test_client:
        yield test_client
