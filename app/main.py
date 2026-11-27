from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routes import customers, health
from app.core.config import Settings, get_settings
from app.core.rate_limit import SlidingWindowRateLimiter


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.state.rate_limiter = SlidingWindowRateLimiter(
        limit=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(customers.router)
    return app


app = create_app()
