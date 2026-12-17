from typing import Optional

import argon2
import pymysql
from pymysql import Connection

from application.services.session_service import SessionService


class UserService:
    public_columns = """user_id, user_first_name AS first_name,
        user_last_name AS last_name, user_login AS login, user_email AS email"""

    def __init__(self, conn: Connection):
        self.connection = conn
        self.PH = argon2.PasswordHasher()
        self.session_service = SessionService(conn)

    def get_user_by_login(self, login: str) -> Optional[dict]:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(
                f"SELECT {self.public_columns}, user_password_hash AS password "
                "FROM users WHERE user_login = %s LIMIT 1", (login,)
            )
            return cursor.fetchone()

    def authenticate(self, user: dict, password: str) -> bool:
        try:
            return self.PH.verify(user['password'], password)
        except (argon2.exceptions.VerificationError, argon2.exceptions.InvalidHashError):
            return False

    def authorization(self, login: str, password: str) -> Optional[str]:
        user = self.get_user_by_login(login)
        if user is None or not self.authenticate(user, password):
            return None
        return self.session_service.create_session(user['user_id'])

    def get_user_by_id(self, user_id: int) -> Optional[dict]:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(f"SELECT {self.public_columns} FROM users WHERE user_id = %s", (user_id,))
            return cursor.fetchone()

    def get_all_users(self, limit: int = 10, page: int = 1) -> list:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(
                f"SELECT {self.public_columns} FROM users ORDER BY user_id LIMIT %s OFFSET %s",
                (limit, (page - 1) * limit),
            )
            return list(cursor.fetchall())

    def _check_login(self, login: str, user_id: Optional[int] = None):
        with self.connection.cursor() as cursor:
            cursor.execute(
                "SELECT user_id FROM users WHERE user_login = %s AND (%s IS NULL OR user_id <> %s)",
                (login, user_id, user_id),
            )
            if cursor.fetchone():
                raise ValueError("Пользователь с таким логином уже существует")

    def create_user(self, first_name: str, last_name: str, login: str, email: str, password: str) -> dict:
        self._check_login(login)
        with self.connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO users (user_first_name, user_last_name, user_login,
                   user_email, user_password_hash) VALUES (%s, %s, %s, %s, %s)""",
                (first_name, last_name, login, email, self.PH.hash(password)),
            )
            user_id = cursor.lastrowid
        self.connection.commit()
        return self.get_user_by_id(user_id)

    def update_user(self, user_id: int, first_name: str, last_name: str, login: str,
                    email: str, password: str) -> Optional[dict]:
        return self.patch_user(user_id, dict(first_name=first_name, last_name=last_name,
                                            login=login, email=email, password=password))

    def patch_user(self, user_id: int, user_data: dict) -> Optional[dict]:
        if self.get_user_by_id(user_id) is None:
            return None
        if 'login' in user_data:
            self._check_login(user_data['login'], user_id)
        columns = dict(first_name='user_first_name', last_name='user_last_name',
                       login='user_login', email='user_email', password='user_password_hash')
        fields, values = [], []
        for field, value in user_data.items():
            if field not in columns or value is None:
                continue
            fields.append(f"{columns[field]} = %s")
            values.append(self.PH.hash(value) if field == 'password' else value)
        if fields:
            with self.connection.cursor() as cursor:
                cursor.execute(f"UPDATE users SET {', '.join(fields)} WHERE user_id = %s",
                               (*values, user_id))
            self.connection.commit()
        return self.get_user_by_id(user_id)

    def delete_user(self, user_id: int) -> bool:
        # users_sessions has NO ACTION; remove children and parent in one transaction.
        self.connection.begin()
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT user_id FROM users WHERE user_id = %s FOR UPDATE", (user_id,))
                if cursor.fetchone() is None:
                    self.connection.rollback()
                    return False
                for table in ('users_sessions', 'users_roles', 'users_menu_items', 'cart', 'vacancy_applications'):
                    cursor.execute(f"DELETE FROM {table} WHERE user_id = %s", (user_id,))
                cursor.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
            self.connection.commit()
            return True
        except Exception:
            self.connection.rollback()
            raise
