import json

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.group_service import GroupService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/group", tags=["groups"])
can_read = Depends(require_permission(Permissions.GroupRead))
can_write = Depends(require_permission(Permissions.GroupWrite))
can_update = Depends(require_permission(Permissions.GroupUpdate))
can_members = Depends(require_permission(Permissions.GroupMembers))
can_delete = Depends(require_permission(Permissions.GroupDelete))


class GroupInput(BaseModel):
    group_name: str = Field(min_length=1, max_length=255)
    group_description: str = Field(min_length=1)


class GroupMembersInput(BaseModel):
    user_ids: list[int] = Field(default_factory=list, max_length=10000)


@router.get("/get_groups", dependencies=[can_read], summary="Получить все группы")
def get_groups(conn: Connection = Depends(mysql_conn)):
    return {"groups": GroupService(conn).get_all()}


@router.get("/get_group/{group_id}", dependencies=[can_read], summary="Получить группу и участников")
def get_group(group_id: int, conn: Connection = Depends(mysql_conn)):
    group = GroupService(conn).get_by_id(group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.post("/create_group", status_code=201, dependencies=[can_write], summary="Создать группу")
def create_group(group: GroupInput, conn: Connection = Depends(mysql_conn)):
    return GroupService(conn).create(group.group_name, group.group_description)


@router.put("/update_group/{group_id}", dependencies=[can_update], summary="Обновить группу")
def update_group(group_id: int, group: GroupInput, conn: Connection = Depends(mysql_conn)):
    updated = GroupService(conn).update(group_id, group.group_name, group.group_description)
    if updated is None:
        raise HTTPException(status_code=404, detail="Group not found")
    return updated


@router.put("/update_group_members/{group_id}", dependencies=[can_members],
            summary="Заменить участников группы")
def update_group_members(group_id: int, members: GroupMembersInput,
                         conn: Connection = Depends(mysql_conn)):
    try:
        updated = GroupService(conn).replace_members(group_id, members.user_ids)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    if updated is None:
        raise HTTPException(status_code=404, detail="Group not found")
    return updated


@router.get("/export/{group_id}", dependencies=[can_read], summary="Скачать участников группы JSON")
def export_group_users(group_id: int, conn: Connection = Depends(mysql_conn)):
    users = GroupService(conn).get_member_export(group_id)
    if users is None:
        raise HTTPException(status_code=404, detail="Group not found")
    content = json.dumps({"users": users}, ensure_ascii=False, indent=2)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=group_{group_id}_users.json"},
    )


@router.delete("/delete_group/{group_id}", dependencies=[can_delete], summary="Удалить группу")
def delete_group(group_id: int, conn: Connection = Depends(mysql_conn)):
    if not GroupService(conn).delete(group_id):
        raise HTTPException(status_code=404, detail="Group not found")
    return {"group_id": group_id, "deleted": True}
