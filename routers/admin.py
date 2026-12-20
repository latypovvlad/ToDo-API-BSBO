from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from dependencies import DB, require_admin
from models import User, Task
from schemas_auth import UserCount

router = APIRouter(prefix="/admin", tags=["Администрирование"],
                   dependencies=[Depends(require_admin)])


@router.get("/users", response_model=list[UserCount])
async def users_with_counts(db: DB):
    query = (
        select(User.id, User.nickname, User.email, User.role,
               func.count(Task.id).label("task_count"))
        .outerjoin(Task, User.id == Task.user_id)
        .group_by(User.id, User.nickname, User.email, User.role)
        .order_by(User.id)
    )
    return (await db.execute(query)).mappings().all()
