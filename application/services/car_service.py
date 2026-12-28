from typing import Optional

import pymysql
from pymysql import Connection


class CarService:
    columns = """car_id, car_brand, car_model, car_year, car_color, car_price,
                 car_mileage, car_description, car_is_available, created_at, updated_at"""

    def __init__(self, conn: Connection):
        self.connection = conn

    def get_all_cars(self) -> list:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(f"SELECT {self.columns} FROM cars ORDER BY car_id")
            return list(cursor.fetchall())

    def get_car_by_id(self, car_id: int) -> Optional[dict]:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(f"SELECT {self.columns} FROM cars WHERE car_id=%s", (car_id,))
            return cursor.fetchone()

    def create_car(self, car_brand: str, car_model: str, car_year: int,
                   car_color: Optional[str], car_price: float, car_mileage: int,
                   car_description: Optional[str], car_is_available: bool):
        with self.connection.cursor() as cursor:
            cursor.execute("""INSERT INTO cars
                (car_brand,car_model,car_year,car_color,car_price,car_mileage,
                 car_description,car_is_available)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
                (car_brand, car_model, car_year, car_color, car_price,
                 car_mileage, car_description, car_is_available))
            car_id = cursor.lastrowid
        self.connection.commit()
        return self.get_car_by_id(car_id)

    def update_car(self, car_id: int, car_brand: str, car_model: str, car_year: int,
                   car_color: Optional[str], car_price: float, car_mileage: int,
                   car_description: Optional[str], car_is_available: bool):
        if self.get_car_by_id(car_id) is None:
            return None
        with self.connection.cursor() as cursor:
            cursor.execute("""UPDATE cars SET
                car_brand=%s,car_model=%s,car_year=%s,car_color=%s,car_price=%s,
                car_mileage=%s,car_description=%s,car_is_available=%s
                WHERE car_id=%s""",
                (car_brand, car_model, car_year, car_color, car_price,
                 car_mileage, car_description, car_is_available, car_id))
        self.connection.commit()
        return self.get_car_by_id(car_id)

    def delete_car(self, car_id: int) -> bool:
        with self.connection.cursor() as cursor:
            cursor.execute('DELETE FROM cars WHERE car_id=%s', (car_id,))
            deleted = cursor.rowcount > 0
        self.connection.commit()
        return deleted
