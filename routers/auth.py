from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from dependencies import DB, Current
from models import User
from schemas_auth import UserCreate, UserResponse, ChangePassword, Token
from auth_utils import verify, password_hash, access_token

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(data: UserCreate, db: DB):
    user = User(nickname=data.nickname, email=data.email.lower(),
                hashed_password=await password_hash(data.password.get_secret_value()))
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(400, "Почта или никнейм уже заняты") from None
    return user


@router.post("/login", response_model=Token)
async def login(db: DB, form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user = await db.scalar(select(User).where(User.email == form.username.strip().lower()))
    if not user or not await verify(user.hashed_password, form.password):
        raise HTTPException(401, "Неверная почта или пароль",
                            headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=access_token(user))


@router.get("/me", response_model=UserResponse)
async def profile(user: Current):
    return user


@router.patch("/change-password")
async def change_password(data: ChangePassword, db: DB, user: Current):
    old = data.old_password.get_secret_value()
    new = data.new_password.get_secret_value()
    if not await verify(user.hashed_password, old):
        raise HTTPException(400, "Старый пароль неверен")
    if old == new:
        raise HTTPException(400, "Выберите другой пароль")
    stmt = (update(User).where(User.id == user.id, User.token_version == user.token_version)
            .values(hashed_password=await password_hash(new), token_version=User.token_version + 1))
    if (await db.execute(stmt)).rowcount != 1:
        raise HTTPException(409, "Данные уже изменились. Войдите заново")
    await db.commit()
    return {"message": "Пароль изменён. Войдите заново"}
