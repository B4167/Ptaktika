from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.menu_service import MenuService
from infrastructure.db.mysql import mysql_conn

from .user_deps import check_session

router = APIRouter(prefix="/menu", tags=["menu"])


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


@router.get("/get_menu_items")
async def get_menu_items(conn: Connection = Depends(mysql_conn), session=Depends(check_session)):
    service = MenuService(conn)
    menu_items = service.get_all_menu_items()
    return {"menu_items": menu_items}


@router.get("/get_menu_items_by_user/{user_id}")
async def get_menu_items_by_user(user_id: int,
                                 conn: Connection = Depends(mysql_conn),
                                 session=Depends(check_session)):
    service = MenuService(conn)
    menu_items = service.get_menu_items_by_user_id(user_id)
    if menu_items is None:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user_id, "menu_items": menu_items}


@router.post("/create_menu_item",
             summary="Создаёт пункт меню",
             description="Эндпоинт, который создаёт новый пункт меню",
             status_code=200,
             response_model=MenuItem)
async def create_menu_item(menu_item: MenuItem,
                           conn: Connection = Depends(mysql_conn)) -> Optional[MenuItem]:
    service = MenuService(conn)
    created_menu_item = service.create_menu_item(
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
            response_model=MenuItem)
async def update_menu_item(menu_item_id: int, menu_item: MenuItem,
                           conn: Connection = Depends(mysql_conn)) -> Optional[MenuItem]:
    service = MenuService(conn)
    updated_menu_item = service.update_menu_item(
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
               status_code=200)
async def delete_menu_item(menu_item_id: int,
                           conn: Connection = Depends(mysql_conn)):
    service = MenuService(conn)
    deleted = service.delete_menu_item(menu_item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Menu item not found")
    return {"menu_item_id": menu_item_id}