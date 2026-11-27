from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import CustomerNotFoundError, EmailAlreadyExistsError


async def customer_not_found_handler(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


async def email_already_exists_handler(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(CustomerNotFoundError, customer_not_found_handler)
    app.add_exception_handler(EmailAlreadyExistsError, email_already_exists_handler)
