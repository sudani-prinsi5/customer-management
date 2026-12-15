import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CustomerNoteCreate(BaseModel):
    note: str = Field(min_length=1)


class CustomerNoteResponse(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    note: str
    created_by: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)