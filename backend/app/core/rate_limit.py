"""Fixed-window rate limiter. Uses Redis when reachable, otherwise a per-process memory store
(fine for dev/tests; production must run with Redis so limits hold across workers)."""
from __future__ import annotations

import threading
import time
from collections.abc import Callable

from fastapi import HTTPException, Request, status

from app.core.config import get_settings

_lock = threading.Lock()
_memory: dict[str, tuple[int, float]] = {}
_redis = None
_redis_checked = False


def _get_redis():
    global _redis, _redis_checked
    if _redis_checked:
        return _redis
    _redis_checked = True
    s = get_settings()
    if s.environment == "test":
        return None
    try:
        import redis

        client = redis.Redis.from_url(s.redis_url, socket_timeout=0.5)
        client.ping()
        _redis = client
    except Exception:
        _redis = None
    return _redis


def hit(key: str, limit: int, window_s: int) -> bool:
    r = _get_redis()
    if r is not None:
        k = f"rl:{key}:{int(time.time() // window_s)}"
        n = r.incr(k)
        if n == 1:
            r.expire(k, window_s)
        return n <= limit
    now = time.time()
    with _lock:
        count, start = _memory.get(key, (0, now))
        if now - start >= window_s:
            count, start = 0, now
        count += 1
        _memory[key] = (count, start)
        return count <= limit


def reset_memory() -> None:
    with _lock:
        _memory.clear()


def rate_limit(name: str, limit: int, window_s: int) -> Callable[[Request], None]:
    def dep(request: Request) -> None:
        ident = request.headers.get("authorization", "")[-24:] or (request.client.host if request.client else "anon")
        if not hit(f"{name}:{ident}", limit, window_s):
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Please wait and try again.")
    return dep
