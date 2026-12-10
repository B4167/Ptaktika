from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.role_service import RoleService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/role", tags=["role"])
can_read_roles = Depends(require_permission(Permissions.RoleRead))
can_write_roles = Depends(require_permission(Permissions.RoleWrite))
can_update_roles = Depends(require_permission(Permissions.RoleUpdate))
can_delete_roles = Depends(require_permission(Permissions.RoleDelete))


class Role(BaseModel):
    role_id: Optional[int] = None
    role_name: str = Field(min_length=1, max_length=255)


class AssignRole(BaseModel):
    user_id: int
    role_id: int


@router.get("/get_roles", dependencies=[can_read_roles], summary="Получить все роли")
def get_roles(conn: Connection = Depends(mysql_conn)):
    return {"roles": RoleService(conn).get_all_roles()}


@router.post("/create_role",
             summary="Создаёт роль",
             description="Эндпоинт, который создаёт новую роль",
             status_code=200,
             response_model=Role,
             dependencies=[can_write_roles])
def create_role(role: Role,
                conn: Connection = Depends(mysql_conn)) -> Optional[Role]:
    created_role = RoleService(conn).create_role(role.role_name)
    return Role(**created_role)


@router.put("/update_role/{role_id}",
            summary="Обновление роли",
            description="Эндпоинт, который обновляет название роли по ID",
            status_code=200,
            response_model=Role,
            dependencies=[can_update_roles])
def update_role(role_id: int, role: Role,
                conn: Connection = Depends(mysql_conn)) -> Optional[Role]:
    updated_role = RoleService(conn).update_role(role_id, role.role_name)
    if updated_role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    return Role(**updated_role)


@router.delete("/delete_role/{role_id}",
               summary="Удаление роли",
               description="Эндпоинт, который удаляет роль по ID",
               status_code=200,
               dependencies=[can_delete_roles])
def delete_role(role_id: int,
                conn: Connection = Depends(mysql_conn)):
    if not RoleService(conn).delete_role(role_id):
        raise HTTPException(status_code=404, detail="Role not found")
    return {"role_id": role_id}


@router.post("/assign_role_to_user",
             summary="Присвоение роли пользователю",
             description="Эндпоинт, который привязывает роль к пользователю",
             status_code=200,
             dependencies=[can_update_roles])
def assign_role_to_user(data: AssignRole,
                        conn: Connection = Depends(mysql_conn)):
    service = RoleService(conn)
    if not service.user_exists(data.user_id):
        raise HTTPException(status_code=404, detail="User not found")
    if service.get_role_by_id(data.role_id) is None:
        raise HTTPException(status_code=404, detail="Role not found")

    assigned = service.assign_role_to_user(data.user_id, data.role_id)
    return {"user_id": data.user_id, "role_id": data.role_id, "assigned": assigned}
