from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.user_service import UserService
from domain.user.roles import UserRoles
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_role
from .user_deps import check_session

router = APIRouter(prefix="/user", tags=["user"])
admin_only = Depends(require_role(UserRoles.Administrator))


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


@router.get("/get_user_by_id/{user_id}", response_model=UserRead)
def get_user(user_id: int, conn: Connection = Depends(mysql_conn), session=Depends(check_session)):
    user = UserService(conn).get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/get_users")
def get_users(limit: int = Query(default=10, ge=1, le=100), page: int = Query(default=1, ge=1),
              conn: Connection = Depends(mysql_conn), session=Depends(check_session)):
    return {"users": UserService(conn).get_all_users(limit, page), "page": page, "limit": limit}


@router.post("/create_user", response_model=UserRead, dependencies=[admin_only], summary="Создать пользователя")
def create_user(user: User, conn: Connection = Depends(mysql_conn)):
    return UserService(conn).create_user(**user.model_dump())


@router.put("/update_user/{user_id}", response_model=UserRead, dependencies=[admin_only], summary="Обновить пользователя")
def update_user(user_id: int, user: User, conn: Connection = Depends(mysql_conn)):
    updated = UserService(conn).update_user(user_id, **user.model_dump())
    if updated is None:
        raise HTTPException(status_code=404, detail="User not found")
    return updated


@router.patch("/update_user/{user_id}", response_model=UserRead, dependencies=[admin_only], summary="Частично обновить пользователя")
def patch_user(user_id: int, user: UserUpdate, conn: Connection = Depends(mysql_conn)):
    updated = UserService(conn).patch_user(user_id, user.model_dump(exclude_none=True))
    if updated is None:
        raise HTTPException(status_code=404, detail="User not found")
    return updated


@router.delete("/delete_user/{user_id}", dependencies=[admin_only], summary="Удалить пользователя")
def delete_user(user_id: int, conn: Connection = Depends(mysql_conn)):
    if not UserService(conn).delete_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user_id}
