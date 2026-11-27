from typing import Optional

import pymysql
from pymysql import Connection


class MenuService:
    def __init__(self, conn: Connection):
        self.connection = conn

    def get_menu_item_by_id(self, menu_item_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT
                menu_item_id,
                menu_item_name,
                menu_item_link,
                menu_item_order,
                menu_item_parent_id,
                icon_name,
                menu_item_is_hidden,
                menu_item_description,
                menu_item_sidebar_hidden
            FROM menu_items
            where menu_item_id = %s
            """, (menu_item_id,)
        )

        menu_item = cursor.fetchone()
        cursor.close()
        return menu_item

    def get_all_menu_items(self) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT
                menu_item_id,
                menu_item_name,
                menu_item_link,
                menu_item_order,
                menu_item_parent_id,
                icon_name,
                menu_item_is_hidden,
                menu_item_description,
                menu_item_sidebar_hidden
            FROM menu_items
            ORDER BY menu_item_order, menu_item_id
            """
        )

        menu_items = cursor.fetchall()
        cursor.close()
        return list(menu_items)

    def get_menu_items_by_user_id(self, user_id: int) -> Optional[list]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            "SELECT user_id FROM users where user_id = %s", (user_id,)
        )
        if cursor.fetchone() is None:
            cursor.close()
            return None

        cursor.execute(
            """
            SELECT
                menu_items.menu_item_id,
                menu_items.menu_item_name,
                menu_items.menu_item_link,
                menu_items.menu_item_order,
                menu_items.menu_item_parent_id,
                menu_items.icon_name,
                menu_items.menu_item_is_hidden,
                menu_items.menu_item_description,
                menu_items.menu_item_sidebar_hidden
            FROM menu_items
            INNER JOIN users_menu_items
                ON users_menu_items.menu_item_id = menu_items.menu_item_id
            where users_menu_items.user_id = %s
            ORDER BY menu_items.menu_item_order, menu_items.menu_item_id
            """, (user_id,)
        )

        menu_items = cursor.fetchall()
        cursor.close()
        return list(menu_items)

    def create_menu_item(self, menu_item_name: str, menu_item_link: Optional[str],
                         menu_item_order: Optional[int], menu_item_parent_id: Optional[int],
                         icon_name: Optional[str], menu_item_is_hidden: bool,
                         menu_item_description: Optional[str],
                         menu_item_sidebar_hidden: Optional[bool]) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            """
            INSERT INTO menu_items (menu_item_name,
                                    menu_item_link,
                                    menu_item_order,
                                    menu_item_parent_id,
                                    icon_name,
                                    menu_item_is_hidden,
                                    menu_item_description,
                                    menu_item_sidebar_hidden)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (menu_item_name, menu_item_link, menu_item_order, menu_item_parent_id,
                  icon_name, menu_item_is_hidden, menu_item_description, menu_item_sidebar_hidden)
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT
                menu_item_id,
                menu_item_name,
                menu_item_link,
                menu_item_order,
                menu_item_parent_id,
                icon_name,
                menu_item_is_hidden,
                menu_item_description,
                menu_item_sidebar_hidden
            FROM menu_items
            where menu_item_id = %s
            """, (cursor.lastrowid,)
        )
        menu_item = cursor.fetchone()
        cursor.close()
        return menu_item

    def update_menu_item(self, menu_item_id: int, menu_item_name: str, menu_item_link: Optional[str],
                         menu_item_order: Optional[int], menu_item_parent_id: Optional[int],
                         icon_name: Optional[str], menu_item_is_hidden: bool,
                         menu_item_description: Optional[str],
                         menu_item_sidebar_hidden: Optional[bool]) -> Optional[dict]:
        if self.get_menu_item_by_id(menu_item_id) is None:
            return None

        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            """
            UPDATE menu_items
            SET menu_item_name = %s,
                menu_item_link = %s,
                menu_item_order = %s,
                menu_item_parent_id = %s,
                icon_name = %s,
                menu_item_is_hidden = %s,
                menu_item_description = %s,
                menu_item_sidebar_hidden = %s
            WHERE menu_item_id = %s
            """, (menu_item_name, menu_item_link, menu_item_order, menu_item_parent_id,
                  icon_name, menu_item_is_hidden, menu_item_description, menu_item_sidebar_hidden,
                  menu_item_id)
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT
                menu_item_id,
                menu_item_name,
                menu_item_link,
                menu_item_order,
                menu_item_parent_id,
                icon_name,
                menu_item_is_hidden,
                menu_item_description,
                menu_item_sidebar_hidden
            FROM menu_items
            where menu_item_id = %s
            """, (menu_item_id,)
        )
        menu_item = cursor.fetchone()
        cursor.close()
        return menu_item

    def delete_menu_item(self, menu_item_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "DELETE FROM menu_items WHERE menu_item_id = %s", (menu_item_id,)
        )
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted