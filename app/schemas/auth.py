
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field
from pydantic import BaseModel, EmailStr, Field
from app.models.user import UserRole


class UserRoleUpdate(BaseModel):
    role: UserRole
class UserStatusUpdate(BaseModel):
    is_active: bool
class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: UUID
    role: str
