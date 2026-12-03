from typing import Optional

import pymysql
from pymysql import Connection


class CartService:
    def __init__(self, conn: Connection):
        self.connection = conn

    def get_cart_by_user_id(self, user_id: int) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT
                cart.cart_id,
                cart.user_id,
                cart.product_id,
                cart.count,
                products.product_name,
                products.product_price,
                products.product_stock,
                products.product_is_available
            FROM cart
            INNER JOIN products ON products.product_id = cart.product_id
            where cart.user_id = %s
            ORDER BY cart.cart_id
            """, (user_id,)
        )

        cart = cursor.fetchall()
        cursor.close()
        return list(cart)

    def get_cart_item(self, user_id: int, product_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT cart_id,
                   user_id,
                   product_id,
                   count
            FROM cart
            where user_id = %s AND product_id = %s
            """, (user_id, product_id)
        )

        cart_item = cursor.fetchone()
        cursor.close()
        return cart_item

    def product_exists(self, product_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            "SELECT product_id FROM products where product_id = %s", (product_id,)
        )

        product = cursor.fetchone()
        cursor.close()
        return product is not None

    def add_product_to_cart(self, user_id: int, product_id: int, count: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cart_item = self.get_cart_item(user_id, product_id)
        if cart_item is None:
            cursor.execute(
                """
                INSERT INTO cart (user_id, product_id, count)
                    VALUES (%s, %s, %s)
                """, (user_id, product_id, count)
            )
            cart_id = cursor.lastrowid
        else:
            cursor.execute(
                "UPDATE cart SET count = %s WHERE cart_id = %s",
                (cart_item["count"] + count, cart_item["cart_id"])
            )
            cart_id = cart_item["cart_id"]

        self.connection.commit()
        cursor.execute(
            """
            SELECT cart_id,
                   user_id,
                   product_id,
                   count
            FROM cart
            where cart_id = %s
            """, (cart_id,)
        )
        created_item = cursor.fetchone()
        cursor.close()
        return created_item

    def update_cart_item_count(self, user_id: int, product_id: int, count: int) -> Optional[dict]:
        cart_item = self.get_cart_item(user_id, product_id)
        if cart_item is None:
            return None

        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "UPDATE cart SET count = %s WHERE cart_id = %s",
            (count, cart_item["cart_id"])
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT cart_id,
                   user_id,
                   product_id,
                   count
            FROM cart
            where cart_id = %s
            """, (cart_item["cart_id"],)
        )
        updated_item = cursor.fetchone()
        cursor.close()
        return updated_item

    def delete_cart_item(self, user_id: int, product_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "DELETE FROM cart WHERE user_id = %s AND product_id = %s",
            (user_id, product_id)
        )
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted