import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action: str
    target_type: str
    target_id: str
    before_data: dict | None
    after_data: dict | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)