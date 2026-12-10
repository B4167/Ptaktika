from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.menu_service import MenuService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/menu", tags=["menu"])
can_read_menu = Depends(require_permission(Permissions.MenuRead))
can_create_menu = Depends(require_permission(Permissions.MenuWrite))
can_update_menu = Depends(require_permission(Permissions.MenuUpdate))
can_delete_menu = Depends(require_permission(Permissions.MenuDelete))


class MenuItem(BaseModel):
    menu_item_id: Optional[int] = None
    menu_item_name: str = Field(min_length=1, max_length=100)
    menu_item_link: Optional[str] = Field(default=None, max_length=256)
    menu_item_order: Optional[int] = None
    menu_item_parent_id: Optional[int] = None
    icon_name: Optional[str] = Field(default=None, max_length=255)
    menu_item_is_hidden: bool = False
    menu_item_description: Optional[str] = Field(default=None, max_length=255)
    menu_item_sidebar_hidden: Optional[bool] = None


@router.get("/get_menu_items", dependencies=[can_read_menu],
            summary="Получить все пункты меню")
def get_menu_items(conn: Connection = Depends(mysql_conn)):
    return {"menu_items": MenuService(conn).get_all_menu_items()}


@router.get("/get_menu_items_by_user/{user_id}", dependencies=[can_read_menu],
            summary="Получить пункты меню пользователя")
def get_menu_items_by_user(user_id: int, conn: Connection = Depends(mysql_conn)):
    menu_items = MenuService(conn).get_menu_items_by_user_id(user_id)
    if menu_items is None:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user_id, "menu_items": menu_items}


@router.post("/create_menu_item",
             summary="Создаёт пункт меню",
             description="Эндпоинт, который создаёт новый пункт меню",
             status_code=200,
             response_model=MenuItem,
             dependencies=[can_create_menu])
def create_menu_item(menu_item: MenuItem,
                     conn: Connection = Depends(mysql_conn)) -> Optional[MenuItem]:
    created_menu_item = MenuService(conn).create_menu_item(
        menu_item.menu_item_name,
        menu_item.menu_item_link,
        menu_item.menu_item_order,
        menu_item.menu_item_parent_id,
        menu_item.icon_name,
        menu_item.menu_item_is_hidden,
        menu_item.menu_item_description,
        menu_item.menu_item_sidebar_hidden,
    )
    return MenuItem(**created_menu_item)


@router.put("/update_menu_item/{menu_item_id}",
            summary="Обновление пункта меню",
            description="Эндпоинт, который обновляет данные пункта меню по ID",
            status_code=200,
            response_model=MenuItem,
            dependencies=[can_update_menu])
def update_menu_item(menu_item_id: int, menu_item: MenuItem,
                     conn: Connection = Depends(mysql_conn)) -> Optional[MenuItem]:
    updated_menu_item = MenuService(conn).update_menu_item(
        menu_item_id,
        menu_item.menu_item_name,
        menu_item.menu_item_link,
        menu_item.menu_item_order,
        menu_item.menu_item_parent_id,
        menu_item.icon_name,
        menu_item.menu_item_is_hidden,
        menu_item.menu_item_description,
        menu_item.menu_item_sidebar_hidden,
    )
    if updated_menu_item is None:
        raise HTTPException(status_code=404, detail="Menu item not found")
    return MenuItem(**updated_menu_item)


@router.delete("/delete_menu_item/{menu_item_id}",
               summary="Удаление пункта меню",
               description="Эндпоинт, который удаляет пункт меню по ID",
               status_code=200,
               dependencies=[can_delete_menu])
def delete_menu_item(menu_item_id: int,
                     conn: Connection = Depends(mysql_conn)):
    if not MenuService(conn).delete_menu_item(menu_item_id):
        raise HTTPException(status_code=404, detail="Menu item not found")
    return {"menu_item_id": menu_item_id}
