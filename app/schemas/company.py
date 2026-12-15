import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    website: HttpUrl | None = None
    industry: str | None = Field(default=None, max_length=100)


class CompanyResponse(BaseModel):
    id: uuid.UUID
    name: str
    website: str | None
    industry: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)