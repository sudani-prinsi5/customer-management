
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
from typing import Optional, Literal
from uuid import UUID
from pydantic import BaseModel
from datetime import datetime
#from app.models.customer import CustomerStatus, CustomerSource
CustomerStatus = Literal[
    "ACTIVE",
    "INACTIVE",
    "PROSPECT",
    "BLOCKED"
]

CustomerSource = Literal[
    "WEBSITE",
    "REFERRAL",
    "LINKEDIN",
    "ADVERTISEMENT",
    "OTHER"
]


# 1. Create Customer Schema
class CustomerCreate(BaseModel):

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr = Field(max_length=255)
    phone: str = Field(min_length=1, max_length=30)

    company_name: Optional[str] = None
    #company_id: Optional[UUID] = None
    job_title: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    address: Optional[str] = None

    status: CustomerStatus = "ACTIVE"
    source: Optional[CustomerSource] = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return str(value).strip().lower()

    @field_validator("first_name", "last_name", "phone")
    @classmethod
    def validate_not_empty(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Field cannot be empty or whitespace only")
        return value


# 2. Update Customer Schema
class CustomerUpdate(CustomerCreate):
    pass


# 3. Customer Response Schema
class CustomerResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    first_name: str
    last_name: str
    email: EmailStr
    phone: str

    company_name: Optional[str] = None
    company_id: Optional[UUID] = None
    job_title: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    address: Optional[str] = None

    status: CustomerStatus
    source: Optional[CustomerSource] = None

    created_at: datetime
    updated_at: datetime


# 4. Pagination Metadata Schema
class PaginationMeta(BaseModel):
    page: int
    limit: int
    total_records: int
    total_pages: int


# 5. Customer List Response Schema
class CustomerListResponse(BaseModel):
    success: bool = True
    data: list[CustomerResponse]
    pagination: PaginationMeta



class CustomerReassign(BaseModel):
    assigned_to_id: UUID

class CustomerPatch(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[EmailStr] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, min_length=1, max_length=30)

    company_name: Optional[str] = None
    company_id: Optional[UUID] = None
    job_title: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    address: Optional[str] = None

    status: Optional[CustomerStatus] = None
    source: Optional[CustomerSource] = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        if value is not None:
            return str(value).strip().lower()
        return value

    @field_validator("first_name", "last_name", "phone")
    @classmethod
    def validate_not_empty(cls, value):
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Field cannot be empty or whitespace only")
        return value                                                