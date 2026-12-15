import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CustomerActivityResponse(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    activity_type: str
    description: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)