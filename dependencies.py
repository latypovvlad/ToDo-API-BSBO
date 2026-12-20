from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from models import Task, User, UserRole
from auth_utils import key

DB = Annotated[AsyncSession, Depends(get_async_session)]
oauth = OAuth2PasswordBearer(tokenUrl="/api/v2/auth/login")


async def get_current_user(db: DB, token: str = Depends(oauth)):
    error = HTTPException(401, "Войдите заново", headers={"WWW-Authenticate": "Bearer"})
    try:
        data = jwt.decode(token, key(), algorithms=["HS256"],
                          options={"require": ["sub", "exp", "ver"]})
        uid = int(data["sub"])
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise error from None
    user = await db.get(User, uid)
    if user is None or data["ver"] != user.token_version:
        raise error
    return user


Current = Annotated[User, Depends(get_current_user)]


async def require_admin(user: Current):
    if user.role != UserRole.ADMIN:
        raise HTTPException(403, "Требуются права администратора")
    return user


def visible(user, *, write=False):
    query = select(Task)
    if not write and user.role == UserRole.ADMIN:
        return query
    return query.where(Task.user_id == user.id)
