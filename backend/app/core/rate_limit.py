import threading
import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request, status
from app.core.config import settings


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by (scope, client_ip)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def clear(self) -> None:
        with self._lock:
            self._hits.clear()

    def check(self, scope: str, client_ip: str) -> None:
        max_requests = max(1, settings.AUTH_RATE_LIMIT_MAX_REQUESTS)
        window_seconds = max(1, settings.AUTH_RATE_LIMIT_WINDOW_SECONDS)
        now = time.monotonic()
        cutoff = now - window_seconds
        key = (scope, client_ip or "unknown")

        with self._lock:
            q = self._hits[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - q[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please wait before trying again.",
                    headers={"Retry-After": str(retry_after)},
                )
            q.append(now)


auth_rate_limiter = SlidingWindowRateLimiter()


def rate_limit_auth(scope: str):
    def _dependency(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        auth_rate_limiter.check(scope, client_ip)

    return _dependency
