from pathlib import Path
import secrets
import uuid
from typing import Optional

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

    def create_link(self, file_id: int, user_id: int, one_time: bool) -> Optional[dict]:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("SELECT file_id FROM user_files WHERE file_id=%s AND user_id=%s",
                           (file_id, user_id))
            if cursor.fetchone() is None:
                return None
            link_uuid = str(uuid.uuid4())
            cursor.execute("""INSERT INTO file_links(file_id,link_uuid,one_time)
                              VALUES(%s,%s,%s)""", (file_id, link_uuid, int(one_time)))
            link_id = cursor.lastrowid
        self.connection.commit()
        return {"link_id": link_id, "file_id": file_id,
                "uuid": link_uuid, "one_time": one_time}

    def consume_link(self, link_uuid: str):
        """Return (file_row, status), incrementing download_count atomically.

        One-time links are consumed by the first successful download. A
        permanent link can be downloaded repeatedly; every download increments
        the database counter.
        """
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            self.connection.begin()
            try:
                cursor.execute("""SELECT fl.link_id,fl.file_id,fl.one_time,fl.download_count,
                                         uf.file_name,uf.file_path,uf.user_id
                                  FROM file_links fl
                                  JOIN user_files uf ON uf.file_id=fl.file_id
                                  WHERE fl.link_uuid=%s FOR UPDATE""", (link_uuid,))
                row = cursor.fetchone()
                if row is None:
                    self.connection.rollback()
                    return None, 'not_found'
                if row['one_time'] and row['download_count'] >= 1:
                    self.connection.rollback()
                    return None, 'used'
                cursor.execute("""UPDATE file_links
                                  SET download_count=download_count+1,
                                      used_at=COALESCE(used_at,CURRENT_TIMESTAMP)
                                  WHERE link_id=%s""", (row['link_id'],))
                self.connection.commit()
                return row, 'ok'
            except Exception:
                self.connection.rollback()
                raise

    def resolve_path(self, relative_path: str) -> Optional[Path]:
        storage_root = self.storage_root.resolve()
        project_root = storage_root.parent.parent
        candidate = (project_root / relative_path).resolve()
        try:
            candidate.relative_to(storage_root)
        except ValueError:
            return None
        return candidate
