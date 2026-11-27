from collections.abc import Sequence
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, status

from app.api.deps import CustomerServiceDep
from app.api.rate_limit import enforce_rate_limit
from app.api.security import verify_api_key
from app.models.customer import Customer, CustomerStatus
from app.schemas.common import ErrorResponse
from app.schemas.customer import CustomerCreate, CustomerRead, CustomerStatusUpdate

router = APIRouter(
    prefix="/customers",
    tags=["customers"],
    # El rate limit va antes que la auth para frenar también los intentos de adivinar la key.
    dependencies=[Depends(enforce_rate_limit), Depends(verify_api_key)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": ErrorResponse},
    },
)

CustomerId = Annotated[int, Path(gt=0, description="ID del cliente")]
NOT_FOUND: dict[int | str, dict[str, Any]] = {status.HTTP_404_NOT_FOUND: {"model": ErrorResponse}}


@router.post(
    "",
    response_model=CustomerRead,
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_409_CONFLICT: {"model": ErrorResponse}},
)
def create_customer(payload: CustomerCreate, service: CustomerServiceDep) -> Customer:
    return service.create(payload)


@router.get("", response_model=list[CustomerRead])
def list_customers(
    service: CustomerServiceDep,
    status_filter: Annotated[
        CustomerStatus | None, Query(alias="status", description="Filtrar por estado")
    ] = None,
) -> Sequence[Customer]:
    return service.list(status_filter)


@router.get("/{customer_id}", response_model=CustomerRead, responses=NOT_FOUND)
def get_customer(customer_id: CustomerId, service: CustomerServiceDep) -> Customer:
    return service.get(customer_id)


@router.patch("/{customer_id}/status", response_model=CustomerRead, responses=NOT_FOUND)
def update_customer_status(
    customer_id: CustomerId, payload: CustomerStatusUpdate, service: CustomerServiceDep
) -> Customer:
    return service.update_status(customer_id, payload.status)
