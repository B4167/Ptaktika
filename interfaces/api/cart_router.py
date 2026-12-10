from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.cart_service import CartService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/cart", tags=["cart"])
# require_permission returns the user_id resolved from the session cookie,
# so cart access stays strictly self-service.


class CartItem(BaseModel):
    product_id: int = Field(gt=0)
    count: int = Field(default=1, gt=0, le=2147483647)


class CartQuantity(BaseModel):
    count: int = Field(gt=0, le=2147483647)


@router.get("/get_cart",
            summary="Корзина пользователя",
            description="Эндпоинт, который возвращает корзину текущего пользователя. "
                        "Пользователь определяется по сессии.")
def get_cart(user_id: int = Depends(require_permission(Permissions.CartRead)),
             conn: Connection = Depends(mysql_conn)):
    return {"user_id": user_id, "cart": CartService(conn).get_cart_by_user_id(user_id)}


@router.post("/add_to_cart",
             summary="Добавление товара в корзину",
             description="Эндпоинт, который добавляет товар в корзину текущего пользователя. "
                         "Если товар уже в корзине, количество увеличивается.",
             status_code=200)
def add_to_cart(item: CartItem,
                user_id: int = Depends(require_permission(Permissions.CartWrite)),
                conn: Connection = Depends(mysql_conn)):
    service = CartService(conn)
    if not service.product_exists(item.product_id):
        raise HTTPException(status_code=404, detail="Product not found")

    return service.add_product_to_cart(user_id, item.product_id, item.count)


@router.put("/update_cart_item/{product_id}",
            summary="Изменение количества товара в корзине",
            description="Эндпоинт, который меняет количество товара в корзине текущего пользователя",
            status_code=200)
def update_cart_item(product_id: int, item: CartQuantity,
                     user_id: int = Depends(require_permission(Permissions.CartUpdate)),
                     conn: Connection = Depends(mysql_conn)):
    updated_item = CartService(conn).update_cart_item_count(user_id, product_id, item.count)
    if updated_item is None:
        raise HTTPException(status_code=404, detail="Cart item not found")
    return updated_item


@router.delete("/delete_from_cart/{product_id}",
               summary="Удаление позиции из корзины",
               description="Эндпоинт, который удаляет товар из корзины текущего пользователя",
               status_code=200)
def delete_from_cart(product_id: int,
                     user_id: int = Depends(require_permission(Permissions.CartDelete)),
                     conn: Connection = Depends(mysql_conn)):
    if not CartService(conn).delete_cart_item(user_id, product_id):
        raise HTTPException(status_code=404, detail="Cart item not found")
    return {"product_id": product_id}
