from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.customer import CustomerStatus


class CustomerCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        json_schema_extra={"examples": [{"name": "Juan Pérez", "email": "juan@example.com"}]},
    )

    name: str = Field(min_length=1, max_length=255)
    email: EmailStr


class CustomerStatusUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid", json_schema_extra={"examples": [{"status": "ACTIVE"}]}
    )

    status: CustomerStatus


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    status: CustomerStatus
    created_at: datetime
