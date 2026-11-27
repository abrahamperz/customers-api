import math
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int


class SlidingWindowRateLimiter:
    """Limita a `limit` peticiones por `window_seconds` y por clave, con ventana deslizante.

    Vive en memoria del proceso: sirve para una sola instancia/worker. Con varias réplicas
    hay que mover el estado a un almacén compartido (p. ej. Redis).
    """

    def __init__(
        self,
        limit: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._limit = limit
        self._window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        # Los endpoints síncronos corren en un threadpool: el estado se comparte entre hilos.
        self._lock = threading.Lock()

    def hit(self, key: str) -> RateLimitResult:
        now = self._clock()
        with self._lock:
            self._evict_expired(now)
            hits = self._hits.setdefault(key, deque())
            if len(hits) >= self._limit:
                retry_after = math.ceil(hits[0] + self._window - now)
                return RateLimitResult(False, self._limit, 0, max(retry_after, 1))
            hits.append(now)
            return RateLimitResult(True, self._limit, self._limit - len(hits), 0)

    def _evict_expired(self, now: float) -> None:
        cutoff = now - self._window
        for key in list(self._hits):
            hits = self._hits[key]
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if not hits:
                del self._hits[key]
