import math
import threading
import time
from collections import deque

from fastapi import Depends, HTTPException, status

from app.api.dependencies.auth import TenantContext, get_tenant_context
from app.core.config import settings


class SlidingWindowRateLimiter:
    """Per-process sliding-window limiter keyed by tenant and bucket.

    Protects a single API process from abuse; deployments running several
    API instances should move the counters to the shared Redis instance.
    """

    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, *, limit: int, window_seconds: int) -> int | None:
        """Record an event; return seconds to wait when the limit is hit."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            events = self._events.setdefault(key, deque())
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= limit:
                return max(1, math.ceil(events[0] + window_seconds - now))
            events.append(now)
            return None

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


rate_limiter = SlidingWindowRateLimiter()


def rate_limit(bucket: str, limit_setting: str):
    async def dependency(
        tenant: TenantContext = Depends(get_tenant_context),
    ) -> None:
        limit = int(getattr(settings, limit_setting))
        retry_after = rate_limiter.check(
            f"{bucket}:{tenant.tenant_id}",
            limit=limit,
            window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
        )
        if retry_after is not None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Limite de requisicoes excedido. Tente novamente em instantes.",
                headers={"Retry-After": str(retry_after)},
            )

    return dependency
