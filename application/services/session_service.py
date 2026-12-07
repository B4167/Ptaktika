import datetime
from secrets import token_hex
from typing import Optional

import pymysql
from pymysql import Connection


class SessionService:
    def __init__(self, conn: Connection):
        self.conn = conn

    def create_session(self, user_id: int) -> str:
        session_id = token_hex(64)
        expires = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
        with self.conn.cursor() as cursor:
            cursor.execute("""INSERT INTO users_sessions(user_session_id, user_id, expires_at)
                              VALUES (%s, %s, %s)""", (session_id, user_id, expires))
        self.conn.commit()
        return session_id

    def get_user_by_session_id(self, session_id: str) -> Optional[dict]:
        with self.conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("""
                SELECT u.user_id, u.user_first_name AS first_name, u.user_last_name AS last_name,
                       u.user_login AS login, u.user_email AS email
                FROM users u JOIN users_sessions s ON s.user_id = u.user_id
                WHERE s.user_session_id = %s AND UTC_TIMESTAMP() < s.expires_at LIMIT 1
            """, (session_id,))
            return cursor.fetchone()

    def check_session(self, session_id: str) -> Optional[str]:
        return session_id if self.get_user_id_by_session_id(session_id) is not None else None

    def get_user_id_by_session_id(self, session_id: str) -> Optional[int]:
        with self.conn.cursor() as cursor:
            cursor.execute("""SELECT s.user_id FROM users_sessions s JOIN users u ON u.user_id=s.user_id
                              WHERE s.user_session_id=%s AND UTC_TIMESTAMP() < s.expires_at LIMIT 1""",
                           (session_id,))
            session = cursor.fetchone()
            return session[0] if session else None

    def delete_session(self, session_id: str) -> str:
        with self.conn.cursor() as cursor:
            cursor.execute("DELETE FROM users_sessions WHERE user_session_id=%s", (session_id,))
        self.conn.commit()
        return session_id
