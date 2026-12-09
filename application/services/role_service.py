from typing import Optional

import pymysql
from pymysql import Connection


class RoleService:
    def __init__(self, conn: Connection):
        self.connection = conn

    def get_role_by_id(self, role_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT role_id,
                   role_name
            FROM roles
            where role_id = %s
            """, (role_id,)
        )

        role = cursor.fetchone()
        cursor.close()
        return role

    def get_all_roles(self) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT role_id,
                   role_name
            FROM roles
            ORDER BY role_id
            """
        )

        roles = cursor.fetchall()
        cursor.close()
        return list(roles)

    def create_role(self, role_name: str) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            "INSERT INTO roles (role_name) VALUES (%s)", (role_name,)
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT role_id,
                   role_name
            FROM roles
            where role_id = %s
            """, (cursor.lastrowid,)
        )
        role = cursor.fetchone()
        cursor.close()
        return role

    def update_role(self, role_id: int, role_name: str) -> Optional[dict]:
        if self.get_role_by_id(role_id) is None:
            return None

        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            "UPDATE roles SET role_name = %s WHERE role_id = %s",
            (role_name, role_id)
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT role_id,
                   role_name
            FROM roles
            where role_id = %s
            """, (role_id,)
        )
        role = cursor.fetchone()
        cursor.close()
        return role

    def delete_role(self, role_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "DELETE FROM roles WHERE role_id = %s", (role_id,)
        )
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted

    def user_exists(self, user_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            "SELECT user_id FROM users where user_id = %s", (user_id,)
        )

        user = cursor.fetchone()
        cursor.close()
        return user is not None

    def get_user_roles(self, user_id: int) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT roles.role_id,
                   roles.role_name
            FROM roles
            INNER JOIN users_roles ON users_roles.role_id = roles.role_id
            where users_roles.user_id = %s
            ORDER BY roles.role_id
            """, (user_id,)
        )

        roles = cursor.fetchall()
        cursor.close()
        return list(roles)

    def assign_role_to_user(self, user_id: int, role_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT user_id
            FROM users_roles
            where user_id = %s AND role_id = %s
            """, (user_id, role_id)
        )
        if cursor.fetchone() is not None:
            cursor.close()
            return False

        try:
            cursor.execute(
                "INSERT INTO users_roles (user_id, role_id) VALUES (%s, %s)",
                (user_id, role_id)
            )
            self.connection.commit()
            return True
        except pymysql.IntegrityError as exc:
            self.connection.rollback()
            if exc.args[0] == 1062:
                return False
            raise
        finally:
            cursor.close()

    def user_has_any_role(self, user_id: int, role_ids: list) -> bool:
        if not role_ids:
            return False

        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        placeholders = ", ".join(["%s"] * len(role_ids))

        cursor.execute(
            f"""
            SELECT roles.role_id
            FROM roles
            INNER JOIN users_roles ON users_roles.role_id = roles.role_id
            where users_roles.user_id = %s AND roles.role_id IN ({placeholders})
            LIMIT 1
            """, (user_id, *role_ids)
        )

        role = cursor.fetchone()
        cursor.close()
        return role is not None

    def user_has_any_permission(self, user_id: int, permission_names: list) -> bool:
        if not permission_names:
            return False

        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        placeholders = ", ".join(["%s"] * len(permission_names))

        cursor.execute(
            f"""
            SELECT permission.permission_id
            FROM permission
            INNER JOIN role_permission ON role_permission.permission_id = permission.permission_id
            INNER JOIN users_roles ON users_roles.role_id = role_permission.role_id
            where users_roles.user_id = %s AND permission.permission_name IN ({placeholders})
            LIMIT 1
            """, (user_id, *permission_names)
        )

        permission = cursor.fetchone()
        cursor.close()
        return permission is not None

    def user_has_role(self, user_id: int, role_name: str) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT roles.role_id
            FROM roles
            INNER JOIN users_roles ON users_roles.role_id = roles.role_id
            where users_roles.user_id = %s AND roles.role_name = %s
            LIMIT 1
            """, (user_id, role_name)
        )

        role = cursor.fetchone()
        cursor.close()
        return role is not None