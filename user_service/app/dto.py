"""DTO для работы с пользователями в user-service."""
from uuid import UUID

from pydantic import BaseModel, EmailStr


class UserCreateDTO(BaseModel):
    email: EmailStr
    name: str


class UserDTO(BaseModel):
    id: UUID
    email: EmailStr
    name: str
