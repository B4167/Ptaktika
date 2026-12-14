from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.user_service import UserService
from application.services.session_service import SessionService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/user", tags=["user"])
can_read_users = Depends(require_permission(Permissions.UserRead))
can_create_users = Depends(require_permission(Permissions.UserWrite))
can_update_users = Depends(require_permission(Permissions.UserUpdate))
can_delete_users = Depends(require_permission(Permissions.UserDelete))


class LogIn(BaseModel):
    login: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=255)


class User(BaseModel):
    first_name: str = Field(min_length=1, max_length=255)
    last_name: str = Field(min_length=1, max_length=255)
    login: str = Field(min_length=1, max_length=255)
    email: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=255)


class UserUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=255)
    last_name: str | None = Field(default=None, min_length=1, max_length=255)
    login: str | None = Field(default=None, min_length=1, max_length=255)
    email: str | None = Field(default=None, min_length=1, max_length=255)
    password: str | None = Field(default=None, min_length=1, max_length=255)


class UserRead(BaseModel):
    user_id: int
    first_name: str
    last_name: str
    login: str
    email: str


@router.post("/login")
def login(resp: Response, user: LogIn, conn: Connection = Depends(mysql_conn)):
    session_id = UserService(conn).authorization(user.login, user.password)
    if session_id is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    resp.set_cookie("session_id", session_id, httponly=True, max_age=86400, samesite="lax")
    return {"message": "Авторизация выполнена"}


@router.post("/logout")
def logout(resp: Response, session_id: str | None = Cookie(default=None, alias="session_id"),
           conn: Connection = Depends(mysql_conn)):
    if session_id:
        SessionService(conn).delete_session(session_id)
    resp.delete_cookie("session_id")
    return {"message": "Выход выполнен"}


@router.get("/get_user_by_id/{user_id}", response_model=UserRead,
            dependencies=[can_read_users], summary="Получить пользователя по id")
def get_user(user_id: int, conn: Connection = Depends(mysql_conn)):
    user = UserService(conn).get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/get_users", dependencies=[can_read_users], summary="Получить всех пользователей")
def get_users(limit: int = Query(default=10, ge=1, le=100), page: int = Query(default=1, ge=1),
              conn: Connection = Depends(mysql_conn)):
    return {"users": UserService(conn).get_all_users(limit, page), "page": page, "limit": limit}


@router.post("/create_user", response_model=UserRead, dependencies=[can_create_users],
             summary="Создать пользователя")
def create_user(user: User, conn: Connection = Depends(mysql_conn)):
    return UserService(conn).create_user(**user.model_dump())


@router.put("/update_user/{user_id}", response_model=UserRead, dependencies=[can_update_users],
            summary="Обновить пользователя")
def update_user(user_id: int, user: User, conn: Connection = Depends(mysql_conn)):
    updated = UserService(conn).update_user(user_id, **user.model_dump())
    if updated is None:
        raise HTTPException(status_code=404, detail="User not found")
    return updated


@router.patch("/update_user/{user_id}", response_model=UserRead, dependencies=[can_update_users],
              summary="Частично обновить пользователя")
def patch_user(user_id: int, user: UserUpdate, conn: Connection = Depends(mysql_conn)):
    updated = UserService(conn).patch_user(user_id, user.model_dump(exclude_none=True))
    if updated is None:
        raise HTTPException(status_code=404, detail="User not found")
    return updated


@router.delete("/delete_user/{user_id}", dependencies=[can_delete_users],
               summary="Удалить пользователя")
def delete_user(user_id: int, conn: Connection = Depends(mysql_conn)):
    if not UserService(conn).delete_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user_id}
