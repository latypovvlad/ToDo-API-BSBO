from enum import Enum
from sqlalchemy import String, Enum as SQLenum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


class UserRole(str, Enum):
    USER = "user"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "public"}

    id: Mapped[int] = mapped_column(primary_key=True)
    nickname: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(
        SQLenum(UserRole, native_enum=False), default=UserRole.USER)
    token_version: Mapped[int] = mapped_column(default=0, server_default="0")
    tasks = relationship("Task", back_populates="owner")
