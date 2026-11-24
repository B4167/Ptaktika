from typing import Optional

import argon2
import pymysql
from pymysql import Connection

from application.services.session_service import SessionService


class UserService:
    def __init__(self, conn: Connection):
        self.connection = conn
        self.PH = argon2.PasswordHasher()
        self.session_service = SessionService(conn)

    def get_user_by_login(self, login: str) -> dict:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT
                user_id,
                user_first_name as first_name,
                user_last_name as last_name,
                user_login as login,
                user_email as email,
                user_password_hash as password
            FROM users
            where user_login = %s
            """, (login,)
        )

        result = cursor.fetchone()
        if result is None:
            return None

        return result

    def authenticate(self, user: dict, password: str):
        try:
            res = self.PH.verify(user['password'], password)
            return res
        except argon2.exceptions.VerifyMismatchError:
            return False

    def authorization(self, login: str, password: str) -> Optional[str]:
        user = self.get_user_by_login(login)
        if user is None:
            return None
        if self.authenticate(user, password):
            return self.session_service.create_session(user['user_id'])
        else:
            return None

    def get_user_by_id(self, user_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT
                user_first_name as first_name,
                user_last_name as last_name,
                user_login as login,
                user_email as email,
                user_password_hash as password
            FROM users
            where user_id = %s
            """, (user_id,)
        )

        user = cursor.fetchone()
        cursor.close()
        return user

    def get_all_users(self) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)

        cursor.execute(
            """
            SELECT
                user_first_name as first_name,
                user_last_name as last_name,
                user_login as login,
                user_email as email,
                user_password_hash as password
            FROM users
            """
        )

        users = cursor.fetchmany()
        cursor.close()
        return list(users)

    def create_user(self, first_name: str, last_name: str, login: str, email: str, password: str) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        password = self.PH.hash(password)
        cursor.execute(
            """
            INSERT INTO users (user_first_name,
                               user_last_name,
                               user_login,
                               user_email,
                               user_password_hash)
                VALUES (%s, %s, %s, %s, %s)
            """, (first_name, last_name, login, email, password)
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT user_first_name    as first_name,
                   user_last_name     as last_name,
                   user_login         as login,
                   user_email         as email,
                   user_password_hash as password
            FROM users
            where user_id = %s
            """, (cursor.lastrowid,)
        )
        user = cursor.fetchone()
        cursor.close()
        return user

    def update_user(self, user_id: int, first_name: str, last_name: str, login: str,
                    email: str, password: str) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        password = self.PH.hash(password)
        cursor.execute(
            """
            UPDATE users
            SET user_first_name = %s,
                user_last_name = %s,
                user_login = %s,
                user_email = %s,
                user_password_hash = %s
            WHERE user_id = %s
            """, (first_name, last_name, login, email, password, user_id)
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT user_first_name    as first_name,
                   user_last_name     as last_name,
                   user_login         as login,
                   user_email         as email,
                   user_password_hash as password
            FROM users
            where user_id = %s
            """, (user_id,)
        )
        user = cursor.fetchone()
        cursor.close()
        return user

    def patch_user(self, user_id: int, user_data: dict) -> Optional[dict]:
        columns = {
            "first_name": "user_first_name",
            "last_name": "user_last_name",
            "login": "user_login",
            "email": "user_email",
            "password": "user_password_hash",
        }
        fields = []
        values = []

        for field, value in user_data.items():
            if field not in columns or value is None:
                continue
            if field == "password":
                value = self.PH.hash(value)
            fields.append(f"{columns[field]} = %s")
            values.append(value)

        if not fields:
            return self.get_user_by_id(user_id)

        values.append(user_id)
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            f"UPDATE users SET {', '.join(fields)} WHERE user_id = %s",
            tuple(values)
        )
        self.connection.commit()
        cursor.execute(
            """
            SELECT user_first_name    as first_name,
                   user_last_name     as last_name,
                   user_login         as login,
                   user_email         as email,
                   user_password_hash as password
            FROM users
            where user_id = %s
            """, (user_id,)
        )
        user = cursor.fetchone()
        cursor.close()
        return user

    def delete_user(self, user_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "DELETE FROM users WHERE user_id = %s", (user_id,)
        )
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted
