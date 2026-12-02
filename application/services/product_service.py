from typing import Optional

import pymysql
from pymysql import Connection


class ProductService:
    def __init__(self, conn: Connection):
        self.connection = conn

    def get_product_by_id(self, product_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT
                product_id,
                product_name,
                product_description,
                product_category,
                product_price,
                product_stock,
                product_is_available
            FROM products
            where product_id = %s
            """, (product_id,)
        )

        product = cursor.fetchone()
        cursor.close()
        return product

    def get_all_products(self, name: Optional[str] = None) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        query = """
            SELECT
                product_id,
                product_name,
                product_description,
                product_category,
                product_price,
                product_stock,
                product_is_available
            FROM products
        """
        if name:
            query += " where product_name LIKE %s"
            query += " ORDER BY product_id"
            cursor.execute(query, (f"%{name}%",))
        else:
            query += " ORDER BY product_id"
            cursor.execute(query)

        products = cursor.fetchall()
        cursor.close()
        return list(products)

    def create_product(self, product_name: str, product_description: Optional[str],
                       product_category: Optional[str], product_price: float,
                       product_stock: int, product_is_available: bool) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            INSERT INTO products (product_name,
                                  product_description,
                                  product_category,
                                  product_price,
                                  product_stock,
                                  product_is_available)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (product_name, product_description, product_category,
                  product_price, product_stock, product_is_available)
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT
                product_id,
                product_name,
                product_description,
                product_category,
                product_price,
                product_stock,
                product_is_available
            FROM products
            where product_id = %s
            """, (cursor.lastrowid,)
        )
        product = cursor.fetchone()
        cursor.close()
        return product

    def update_product(self, product_id: int, product_name: str, product_description: Optional[str],
                       product_category: Optional[str], product_price: float,
                       product_stock: int, product_is_available: bool) -> Optional[dict]:
        if self.get_product_by_id(product_id) is None:
            return None

        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            UPDATE products
            SET product_name = %s,
                product_description = %s,
                product_category = %s,
                product_price = %s,
                product_stock = %s,
                product_is_available = %s
            WHERE product_id = %s
            """, (product_name, product_description, product_category,
                  product_price, product_stock, product_is_available, product_id)
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT
                product_id,
                product_name,
                product_description,
                product_category,
                product_price,
                product_stock,
                product_is_available
            FROM products
            where product_id = %s
            """, (product_id,)
        )
        product = cursor.fetchone()
        cursor.close()
        return product

    def delete_product(self, product_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "DELETE FROM products WHERE product_id = %s", (product_id,)
        )
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted