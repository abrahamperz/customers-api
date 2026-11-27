from fastapi import HTTPException, Request, Response, status

from app.core.rate_limit import SlidingWindowRateLimiter


def enforce_rate_limit(request: Request, response: Response) -> None:
    limiter: SlidingWindowRateLimiter = request.app.state.rate_limiter
    # Detrás de un proxy, client.host es el proxy: habría que usar X-Forwarded-For de confianza.
    client_ip = request.client.host if request.client else "unknown"
    result = limiter.hit(client_ip)

    headers = {
        "X-RateLimit-Limit": str(result.limit),
        "X-RateLimit-Remaining": str(result.remaining),
    }
    if not result.allowed:
        headers["Retry-After"] = str(result.retry_after)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded, try again later",
            headers=headers,
        )
    response.headers.update(headers)
