from unittest.mock import AsyncMock, patch

from app.api.dependencies.rate_limit import SlidingWindowRateLimiter


def test_limiter_blocks_after_limit_and_isolates_keys():
    limiter = SlidingWindowRateLimiter()
    assert limiter.check("chat:tenant-a", limit=2, window_seconds=60) is None
    assert limiter.check("chat:tenant-a", limit=2, window_seconds=60) is None
    retry_after = limiter.check("chat:tenant-a", limit=2, window_seconds=60)
    assert retry_after is not None and retry_after >= 1
    assert limiter.check("chat:tenant-b", limit=2, window_seconds=60) is None
    assert limiter.check("search:tenant-a", limit=2, window_seconds=60) is None


def test_search_route_returns_429_with_retry_after(client_with_fake_db, monkeypatch):
    monkeypatch.setattr(
        "app.api.dependencies.rate_limit.settings.RATE_LIMIT_SEARCH_PER_WINDOW", 1
    )
    retrieval_service = AsyncMock()
    retrieval_service.retrieve.return_value = AsyncMock(results=[], diagnostics=AsyncMock())
    retrieval_service.retrieve.return_value.diagnostics.as_dict.return_value = {}

    with patch("app.api.routes.search.retrieval_service", retrieval_service):
        first = client_with_fake_db.post(
            "/search", json={"query": "manual"}, headers={"X-Tenant-ID": "tenant-a"}
        )
        second = client_with_fake_db.post(
            "/search", json={"query": "manual"}, headers={"X-Tenant-ID": "tenant-a"}
        )
        other_tenant = client_with_fake_db.post(
            "/search", json={"query": "manual"}, headers={"X-Tenant-ID": "tenant-b"}
        )

    assert first.status_code == 200
    assert second.status_code == 429
    assert int(second.headers["Retry-After"]) >= 1
    assert other_tenant.status_code == 200
