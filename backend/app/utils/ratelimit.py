"""In-memory sliding-window limiter. Limits are per server process."""
import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.utils.errors import AppError

_hits: dict[str, deque] = defaultdict(deque)
_lock = threading.Lock()


def reset() -> None:
    _hits.clear()


def limit(name: str, max_hits: int, window_seconds: int):
    def dependency(request: Request):
        key = f"{name}:{request.client.host if request.client else 'unknown'}"
        now = time.monotonic()
        with _lock:
            q = _hits[key]
            while q and now - q[0] > window_seconds:
                q.popleft()
            if len(q) >= max_hits:
                raise AppError("Too many attempts. Please wait a few minutes and try again.", 429, "rate_limited")
            q.append(now)
            if len(_hits) > 10000:
                for k in [k for k, v in _hits.items() if not v or now - v[-1] > 3600]:
                    del _hits[k]
    return dependency
