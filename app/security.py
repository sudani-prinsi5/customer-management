
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from pydantic import Field, SecretStr
from pwdlib import PasswordHash
from pydantic_settings import BaseSettings, SettingsConfigDict

password_hash = PasswordHash.recommended()


class SecuritySettings(BaseSettings):
    secret_key: SecretStr | None = None
    access_token_expire_minutes: int = Field(default=30, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


security_settings = SecuritySettings()

if security_settings.secret_key is None:
    raise RuntimeError("SECRET_KEY is missing from environment variables")

SECRET_KEY = security_settings.secret_key.get_secret_value()

ALGORITHM = "HS256" #signing algorithm for jwt
ACCESS_TOKEN_EXPIRE_MINUTES = security_settings.access_token_expire_minutes


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


def create_access_token(user_id: UUID, role: str) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now, #Issued At
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
    )
