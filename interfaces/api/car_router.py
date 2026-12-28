from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.car_service import CarService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/car", tags=["cars"])
can_read = Depends(require_permission(Permissions.CarRead))
can_write = Depends(require_permission(Permissions.CarWrite))
can_update = Depends(require_permission(Permissions.CarUpdate))
can_delete = Depends(require_permission(Permissions.CarDelete))


class CarInput(BaseModel):
    car_brand: str = Field(min_length=1, max_length=100)
    car_model: str = Field(min_length=1, max_length=100)
    car_year: int = Field(ge=1886, le=2100)
    car_color: Optional[str] = Field(default=None, max_length=50)
    car_price: float = Field(ge=0, le=9999999999.99, allow_inf_nan=False)
    car_mileage: int = Field(default=0, ge=0, le=10000000)
    car_description: Optional[str] = Field(default=None, max_length=500)
    car_is_available: bool = True


class CarRead(CarInput):
    car_id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


@router.post("/create_car", status_code=201, response_model=CarRead,
             dependencies=[can_write], summary="Создать машину")
def create_car(car: CarInput, conn: Connection = Depends(mysql_conn)):
    return CarService(conn).create_car(**car.model_dump())


@router.get("/get_cars", dependencies=[can_read], summary="Получить все машины")
def get_cars(conn: Connection = Depends(mysql_conn)):
    return {"cars": CarService(conn).get_all_cars()}


@router.get("/get_car/{car_id}", dependencies=[can_read], summary="Получить машину по ID")
def get_car(car_id: int, conn: Connection = Depends(mysql_conn)):
    car = CarService(conn).get_car_by_id(car_id)
    if car is None:
        raise HTTPException(status_code=404, detail="Car not found")
    return car


@router.put("/update_car/{car_id}", response_model=CarRead,
            dependencies=[can_update], summary="Обновить машину")
def update_car(car_id: int, car: CarInput, conn: Connection = Depends(mysql_conn)):
    updated = CarService(conn).update_car(car_id, **car.model_dump())
    if updated is None:
        raise HTTPException(status_code=404, detail="Car not found")
    return updated


@router.delete("/delete_car/{car_id}", dependencies=[can_delete],
               summary="Удалить машину")
def delete_car(car_id: int, conn: Connection = Depends(mysql_conn)):
    if not CarService(conn).delete_car(car_id):
        raise HTTPException(status_code=404, detail="Car not found")
    return {"car_id": car_id, "deleted": True}
