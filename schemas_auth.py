from typing import Annotated
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr
from models import UserRole

Password = Annotated[SecretStr, Field(min_length=8, max_length=128)]


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nickname: str = Field(min_length=3, max_length=50, pattern=r"^[\w.-]+$")
    email: EmailStr = Field(max_length=254)
    password: Password


class ChangePassword(BaseModel):
    model_config = ConfigDict(extra="forbid")
    old_password: SecretStr
    new_password: Password


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nickname: str
    email: str
    role: UserRole


class UserCount(UserResponse):
    task_count: int


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
