from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routes import customers, health
from app.core.config import get_settings


def create_app() -> FastAPI:
    app = FastAPI(title=get_settings().app_name, version="0.1.0")
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(customers.router)
    return app


app = create_app()
