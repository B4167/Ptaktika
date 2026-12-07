from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.role_service import RoleService
from infrastructure.db.mysql import mysql_conn

from .user_deps import check_session
from .role_deps import require_role
from domain.user.roles import UserRoles

router = APIRouter(prefix="/role", tags=["role"])


class Role(BaseModel):
    role_id: Optional[int] = None
    role_name: str = Field(min_length=1, max_length=255)


class AssignRole(BaseModel):
    user_id: int
    role_id: int


@router.get("/get_roles")
async def get_roles(conn: Connection = Depends(mysql_conn), session=Depends(check_session)):
    service = RoleService(conn)
    roles = service.get_all_roles()
    return {"roles": roles}


@router.post("/create_role",
             summary="Создаёт роль",
             description="Эндпоинт, который создаёт новую роль",
             status_code=200,
             response_model=Role)
async def create_role(role: Role,
                      conn: Connection = Depends(mysql_conn),
                              access=Depends(require_role(UserRoles.Administrator))) -> Optional[Role]:
    service = RoleService(conn)
    created_role = service.create_role(role.role_name)
    return Role(**created_role)


@router.put("/update_role/{role_id}",
            summary="Обновление роли",
            description="Эндпоинт, который обновляет название роли по ID",
            status_code=200,
            response_model=Role)
async def update_role(role_id: int, role: Role,
                      conn: Connection = Depends(mysql_conn),
                              access=Depends(require_role(UserRoles.Administrator))) -> Optional[Role]:
    service = RoleService(conn)
    updated_role = service.update_role(role_id, role.role_name)
    if updated_role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    return Role(**updated_role)


@router.delete("/delete_role/{role_id}",
               summary="Удаление роли",
               description="Эндпоинт, который удаляет роль по ID",
               status_code=200)
async def delete_role(role_id: int,
                      conn: Connection = Depends(mysql_conn),
                              access=Depends(require_role(UserRoles.Administrator))):
    service = RoleService(conn)
    deleted = service.delete_role(role_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Role not found")
    return {"role_id": role_id}


@router.post("/assign_role_to_user",
             summary="Присвоение роли пользователю",
             description="Эндпоинт, который привязывает роль к пользователю",
             status_code=200)
async def assign_role_to_user(data: AssignRole,
                              conn: Connection = Depends(mysql_conn),
                              access=Depends(require_role(UserRoles.Administrator))):
    service = RoleService(conn)
    if not service.user_exists(data.user_id):
        raise HTTPException(status_code=404, detail="User not found")
    if service.get_role_by_id(data.role_id) is None:
        raise HTTPException(status_code=404, detail="Role not found")

    assigned = service.assign_role_to_user(data.user_id, data.role_id)
    return {"user_id": data.user_id, "role_id": data.role_id, "assigned": assigned}