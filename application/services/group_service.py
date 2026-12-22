import pymysql
from pymysql import Connection


class GroupService:
    columns = "group_id, group_name, group_description, created_at, updated_at"

    def __init__(self, conn: Connection):
        self.connection = conn

    def get_all(self) -> list:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(f"SELECT {self.columns} FROM `groups` ORDER BY group_id")
            return list(cursor.fetchall())

    def get_by_id(self, group_id: int):
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(f"SELECT {self.columns} FROM `groups` WHERE group_id=%s", (group_id,))
            group = cursor.fetchone()
            if group is None:
                return None
            cursor.execute("SELECT user_id FROM group_users WHERE group_id=%s ORDER BY user_id", (group_id,))
            group['user_ids'] = [row['user_id'] for row in cursor.fetchall()]
            return group

    def create(self, group_name: str, group_description: str):
        with self.connection.cursor() as cursor:
            cursor.execute("INSERT INTO `groups`(group_name,group_description) VALUES(%s,%s)",
                           (group_name, group_description))
            group_id = cursor.lastrowid
        self.connection.commit()
        return self.get_by_id(group_id)

    def update(self, group_id: int, group_name: str, group_description: str):
        with self.connection.cursor() as cursor:
            cursor.execute("UPDATE `groups` SET group_name=%s,group_description=%s WHERE group_id=%s",
                           (group_name, group_description, group_id))
            changed = cursor.rowcount > 0
        self.connection.commit()
        return self.get_by_id(group_id) if changed else None

    def replace_members(self, group_id: int, user_ids: list[int]):
        if self.get_by_id(group_id) is None:
            return None
        with self.connection.cursor() as cursor:
            cursor.execute("DELETE FROM group_users WHERE group_id=%s", (group_id,))
            if user_ids:
                placeholders = ','.join(['%s'] * len(user_ids))
                cursor.execute(f"SELECT user_id FROM users WHERE user_id IN ({placeholders})", tuple(user_ids))
                valid = {row[0] for row in cursor.fetchall()}
                missing = set(user_ids) - valid
                if missing:
                    raise ValueError(f"Пользователи не найдены: {sorted(missing)}")
                cursor.executemany("INSERT INTO group_users(group_id,user_id) VALUES(%s,%s)",
                                  [(group_id, user_id) for user_id in user_ids])
        self.connection.commit()
        return self.get_by_id(group_id)

    def get_member_export(self, group_id: int) -> list | None:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("SELECT group_id FROM `groups` WHERE group_id=%s", (group_id,))
            if cursor.fetchone() is None:
                return None
            cursor.execute("""SELECT u.user_id, u.user_first_name, u.user_last_name,
                                      u.user_login, u.user_email
                               FROM group_users gu
                               JOIN users u ON u.user_id=gu.user_id
                               WHERE gu.group_id=%s ORDER BY u.user_id""", (group_id,))
            return list(cursor.fetchall())

    def delete(self, group_id: int) -> bool:
        with self.connection.cursor() as cursor:
            cursor.execute("DELETE FROM `groups` WHERE group_id=%s", (group_id,))
            deleted = cursor.rowcount > 0
        self.connection.commit()
        return deleted
