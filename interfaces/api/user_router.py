import datetime
import json
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from pymysql import Connection
from starlette.responses import Response

from application.services.user_service import UserService
from infrastructure.db.mysql import mysql_conn

from .user_deps import check_session
from .role_deps import require_role
from domain.user.roles import UserRoles

router = APIRouter(prefix="/user", tags=["user"])

class LogIn(BaseModel):
    login: str
    password: str


class User(BaseModel):
    first_name: str
    last_name: str
    login: str
    email: str
    password: str


class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    login: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None


@router.post("/login")
async def login(resp: Response, user:LogIn, conn: Connection = Depends(mysql_conn)):
    service = UserService(conn)
    res = service.authorization(login=user.login, password=user.password )
    if res is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    else:
        resp.status_code = 200
        resp.set_cookie(key="session_id", value=res, httponly=True, expires=datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1))
        return resp


@router.get("/get_user_by_id/{user_id}")
async def get_user(user_id: int, conn: Connection = Depends(mysql_conn), session = Depends(check_session)):
    service = UserService(conn)
    user = service.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user_id}


@router.get("/get_users")
async def get_users(limit: Optional[int] = 10, page: Optional[int] = 1,  conn: Connection = Depends(mysql_conn), session = Depends(check_session)):
    service = UserService(conn)
    users = service.get_all_users()
    return {"users":users,
            "page": page,
            "limit": limit}


@router.post("/create_user",
             summary="Создаёт пользователя",
             description="Эндпоинт, который создаёт нового пользователя",
             status_code=200,
             response_model=User)
async def create_user(user: User, conn: Connection = Depends(mysql_conn),
                      role=Depends(require_role(UserRoles.Administrator))) -> Optional[User]:
    service = UserService(conn)
    created_user = service.create_user(
        user.first_name,
        user.last_name,
        user.login,
        user.email,
        user.password,
    )
    return User(**created_user)


@router.put("/update_user/{user_id}",
            summary="Полное обновление пользователя",
            description="Эндпоинт, который полностью заменяет данные пользователя",
            status_code=200,
            response_model=User)
async def update_user(user_id: int, user: User,
                      conn: Connection = Depends(mysql_conn)) -> Optional[User]:
    service = UserService(conn)
    updated_user = service.update_user(
        user_id,
        user.first_name,
        user.last_name,
        user.login,
        user.email,
        user.password,
    )
    if updated_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return User(**updated_user)


@router.patch("/update_user/{user_id}",
              summary="Частичное обновление пользователя",
              description="Эндпоинт, который частично обновляет данные пользователя",
              status_code=200,
              response_model=UserUpdate)
async def patch_user(user_id: int, user: UserUpdate,
                     conn: Connection = Depends(mysql_conn)) -> Optional[UserUpdate]:
    service = UserService(conn)
    updated_user = service.patch_user(
        user_id,
        user.model_dump(exclude_none=True),
    )
    if updated_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return UserUpdate(**updated_user)


@router.delete("/delete_user/{user_id}",
               summary="Удаление пользователя",
               description="Эндпоинт, который удаляет пользователя по ID",
               status_code=200)
async def delete_user(user_id: int, soft_delete: bool = False,
                      conn: Connection = Depends(mysql_conn)):
    service = UserService(conn)
    deleted = service.delete_user(user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user_id}
