import os
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from starlette.concurrency import run_in_threadpool

hasher = PasswordHasher()


def key():
    value = os.getenv("SECRET_KEY", "")
    if len(value.encode()) < 32:
        raise RuntimeError("Укажите случайный SECRET_KEY длиной от 32 байт")
    return value


async def password_hash(password):
    return await run_in_threadpool(hasher.hash, password)


async def verify(stored, password):
    try:
        return await run_in_threadpool(hasher.verify, stored, password)
    except VerifyMismatchError:
        return False


def access_token(user):
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user.id), "ver": user.token_version,
                       "iat": now, "exp": now + timedelta(minutes=30)},
                      key(), algorithm="HS256")
