from pathlib import Path
import secrets

import pymysql
from pymysql import Connection


class FileService:
    def __init__(self, conn: Connection, storage_root: Path):
        self.connection = conn
        self.storage_root = storage_root

    def save_metadata(self, file_name: str, relative_path: str, user_id: int):
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("""INSERT INTO user_files(file_name,file_path,user_id)
                              VALUES(%s,%s,%s)""", (file_name, relative_path, user_id))
            file_id = cursor.lastrowid
        self.connection.commit()
        return self.get_by_id(file_id)

    def get_by_id(self, file_id: int):
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("""SELECT file_id,file_name,file_path,user_id,uploaded_at
                              FROM user_files WHERE file_id=%s""", (file_id,))
            return cursor.fetchone()

    def get_for_user(self, user_id: int) -> list:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("""SELECT file_id,file_name,file_path,user_id,uploaded_at
                              FROM user_files WHERE user_id=%s ORDER BY uploaded_at DESC,file_id DESC""",
                           (user_id,))
            return list(cursor.fetchall())

    def allocate_path(self, original_name: str, user_id: int) -> tuple[str, Path]:
        safe_name = Path(original_name).name
        suffix = Path(safe_name).suffix[:20]
        stored_name = f"{user_id}_{secrets.token_hex(16)}{suffix}"
        destination = self.storage_root / stored_name
        relative_path = str(Path('storage') / 'uploads' / stored_name)
        return relative_path, destination
