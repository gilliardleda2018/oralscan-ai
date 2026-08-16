from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from threading import Lock
import time

from fastapi import HTTPException, Request, Response, status

from app.core.config import settings
from app.core.security import AuthenticatedUser


@dataclass(frozen=True)
class RateLimitStatus:
    limit: int
    remaining: int
    reset_seconds: int


class InMemoryRateLimiter:
    def __init__(
        self, limit: int | None = None, window_seconds: int | None = None
    ) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()
        self.limit = limit
        self.window_seconds = window_seconds

    def check(self, key: str, now: float | None = None) -> RateLimitStatus:
        current = time.monotonic() if now is None else now
        window = self.window_seconds or settings.rate_limit_window_seconds
        limit = self.limit or settings.rate_limit_requests
        if limit < 1 or window < 1:
            raise RuntimeError("Rate limit settings must be positive.")
        with self._lock:
            events = self._events[key]
            while events and events[0] <= current - window:
                events.popleft()
            if len(events) >= limit:
                retry_after = max(1, int(window - (current - events[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Limite de requisições excedido.",
                    headers={"Retry-After": str(retry_after)},
                )
            events.append(current)
            remaining = max(0, limit - len(events))
            reset = max(1, int(window - (current - events[0])))
        return RateLimitStatus(limit=limit, remaining=remaining, reset_seconds=reset)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


rate_limiter = InMemoryRateLimiter()


def enforce_rate_limit(
    request: Request, response: Response, user: AuthenticatedUser
) -> None:
    route = request.scope.get("route")
    route_path = getattr(route, "path", request.url.path)
    result = rate_limiter.check(f"{user.username}:{request.method}:{route_path}")
    response.headers["X-RateLimit-Limit"] = str(result.limit)
    response.headers["X-RateLimit-Remaining"] = str(result.remaining)
    response.headers["X-RateLimit-Reset"] = str(result.reset_seconds)
