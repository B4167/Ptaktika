from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.product_service import ProductService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/product", tags=["product"])
can_read_products = Depends(require_permission(Permissions.ProductRead))
can_write_products = Depends(require_permission(Permissions.ProductWrite))
can_update_products = Depends(require_permission(Permissions.ProductUpdate))
can_delete_products = Depends(require_permission(Permissions.ProductDelete))


class Product(BaseModel):
    product_id: Optional[int] = None
    product_name: str = Field(min_length=1, max_length=255)
    product_description: Optional[str] = Field(default=None, max_length=255)
    product_category: Optional[str] = Field(default=None, max_length=100)
    product_price: float = Field(ge=0, le=99999999.99, allow_inf_nan=False)
    product_stock: int = Field(default=0, ge=0, le=2147483647)
    product_is_available: bool = True


@router.post("/create_product",
             summary="Создаёт товар",
             description="Эндпоинт, который создаёт новый товар каталога",
             status_code=200,
             response_model=Product,
             dependencies=[can_write_products])
def create_product(product: Product,
                   conn: Connection = Depends(mysql_conn)) -> Optional[Product]:
    created_product = ProductService(conn).create_product(
        product.product_name,
        product.product_description,
        product.product_category,
        product.product_price,
        product.product_stock,
        product.product_is_available,
    )
    return Product(**created_product)


@router.get("/get_products",
            summary="Список товаров",
            description="Эндпоинт, который возвращает все товары каталога. "
                        "Параметр name фильтрует товары по названию.",
            dependencies=[can_read_products])
def get_products(name: Optional[str] = Query(default=None,
                                             description="Фильтр по названию товара"),
                 conn: Connection = Depends(mysql_conn)):
    return {"products": ProductService(conn).get_all_products(name)}


@router.put("/update_product/{product_id}",
            summary="Обновление товара",
            description="Эндпоинт, который обновляет данные товара по ID",
            status_code=200,
            response_model=Product,
            dependencies=[can_update_products])
def update_product(product_id: int, product: Product,
                   conn: Connection = Depends(mysql_conn)) -> Optional[Product]:
    updated_product = ProductService(conn).update_product(
        product_id,
        product.product_name,
        product.product_description,
        product.product_category,
        product.product_price,
        product.product_stock,
        product.product_is_available,
    )
    if updated_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return Product(**updated_product)


@router.delete("/delete_product/{product_id}",
               summary="Удаление товара",
               description="Эндпоинт, который удаляет товар по ID",
               status_code=200,
               dependencies=[can_delete_products])
def delete_product(product_id: int,
                   conn: Connection = Depends(mysql_conn)):
    if not ProductService(conn).delete_product(product_id):
        raise HTTPException(status_code=404, detail="Product not found")
    return {"product_id": product_id}
