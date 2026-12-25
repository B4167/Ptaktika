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

    def create_link(self, file_id: int, user_id: int, one_time: bool,
                    expires_in_minutes: Optional[int] = None) -> Optional[dict]:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("SELECT file_id FROM user_files WHERE file_id=%s AND user_id=%s",
                           (file_id, user_id))
            if cursor.fetchone() is None:
                return None
            link_uuid = str(uuid.uuid4())
            if expires_in_minutes is None:
                cursor.execute("""INSERT INTO file_links(file_id,link_uuid,one_time)
                                  VALUES(%s,%s,%s)""", (file_id, link_uuid, int(one_time)))
            else:
                cursor.execute("""INSERT INTO file_links(file_id,link_uuid,one_time,expires_at)
                                  VALUES(%s,%s,%s,DATE_ADD(NOW(), INTERVAL %s MINUTE))""",
                               (file_id, link_uuid, int(one_time), expires_in_minutes))
            link_id = cursor.lastrowid
            cursor.execute('SELECT expires_at FROM file_links WHERE link_id=%s', (link_id,))
            expires_at = cursor.fetchone()['expires_at']
        self.connection.commit()
        return {"link_id": link_id, "file_id": file_id,
                "uuid": link_uuid, "one_time": one_time, "expires_at": expires_at}

    def consume_link(self, link_uuid: str):
        """Return (file_row, status), incrementing download_count atomically."""
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            self.connection.begin()
            try:
                cursor.execute("""SELECT fl.link_id,fl.file_id,fl.one_time,fl.download_count,
                                         fl.expires_at,
                                         (fl.expires_at IS NOT NULL AND fl.expires_at <= NOW()) AS is_expired,
                                         uf.file_name,uf.file_path,uf.user_id
                                  FROM file_links fl
                                  JOIN user_files uf ON uf.file_id=fl.file_id
                                  WHERE fl.link_uuid=%s FOR UPDATE""", (link_uuid,))
                row = cursor.fetchone()
                if row is None:
                    self.connection.rollback()
                    return None, 'not_found'
                if row['is_expired']:
                    self.connection.rollback()
                    return None, 'expired'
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

    def get_links(self, user_id: int, file_id: Optional[int] = None,
                  link_type: Optional[str] = None) -> list:
        conditions = ['uf.user_id=%s']
        values = [user_id]
        if file_id is not None:
            conditions.append('fl.file_id=%s')
            values.append(file_id)
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("""SELECT fl.link_id,fl.file_id,fl.link_uuid,fl.one_time,
                                     fl.download_count,fl.created_at,fl.used_at,fl.expires_at,
                                     (fl.expires_at IS NOT NULL AND fl.expires_at <= NOW()) AS is_expired,
                                     (fl.one_time=1 AND (fl.download_count>=1 OR fl.used_at IS NOT NULL)) AS is_used_one_time
                              FROM file_links fl
                              JOIN user_files uf ON uf.file_id=fl.file_id
                              WHERE """ + ' AND '.join(conditions) +
                           ' ORDER BY fl.link_id DESC', tuple(values))
            rows = list(cursor.fetchall())
        normalized = (link_type or 'all').lower().replace('-', '_')
        for row in rows:
            one_time = bool(row['one_time'])
            used_one = bool(row['is_used_one_time'])
            expired = bool(row['is_expired'])
            if expired:
                row['status'] = 'expired'
            elif used_one:
                row['status'] = 'expired_one_time'
            elif one_time:
                row['status'] = 'one_time'
            elif row['expires_at'] is not None:
                row['status'] = 'timed'
            else:
                row['status'] = 'permanent'
        if normalized in ('all', 'все'):
            return rows
        if normalized == 'permanent':
            return [r for r in rows if not r['one_time'] and r['expires_at'] is None]
        if normalized == 'one_time':
            return [r for r in rows if r['one_time'] and not r['is_used_one_time'] and not r['is_expired']]
        if normalized in ('expired_one_time', 'used_one_time'):
            return [r for r in rows if r['is_used_one_time']]
        if normalized == 'expired':
            return [r for r in rows if r['is_expired']]
        if normalized in ('timed', 'time_limited'):
            return [r for r in rows if r['expires_at'] is not None and not r['is_expired']]
        raise ValueError('Unknown link_type')

    def delete_link(self, link_id: int, user_id: int) -> bool:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            self.connection.begin()
            try:
                cursor.execute("""SELECT fl.link_id
                                  FROM file_links fl
                                  JOIN user_files uf ON uf.file_id=fl.file_id
                                  WHERE fl.link_id=%s AND uf.user_id=%s FOR UPDATE""",
                               (link_id, user_id))
                if cursor.fetchone() is None:
                    self.connection.rollback()
                    return False
                cursor.execute('DELETE FROM file_links WHERE link_id=%s', (link_id,))
                self.connection.commit()
                return True
            except Exception:
                self.connection.rollback()
                raise

    def delete_links_for_file(self, file_id: int, user_id: int) -> Optional[int]:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            self.connection.begin()
            try:
                cursor.execute("""SELECT file_id FROM user_files
                                  WHERE file_id=%s AND user_id=%s FOR UPDATE""",
                               (file_id, user_id))
                if cursor.fetchone() is None:
                    self.connection.rollback()
                    return None
                cursor.execute('DELETE FROM file_links WHERE file_id=%s', (file_id,))
                deleted = cursor.rowcount
                self.connection.commit()
                return deleted
            except Exception:
                self.connection.rollback()
                raise

    def delete_file(self, file_id: int, user_id: int) -> bool:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            self.connection.begin()
            try:
                cursor.execute("""SELECT file_path FROM user_files
                                  WHERE file_id=%s AND user_id=%s FOR UPDATE""",
                               (file_id, user_id))
                row = cursor.fetchone()
                if row is None:
                    self.connection.rollback()
                    return False
                cursor.execute('DELETE FROM user_files WHERE file_id=%s AND user_id=%s',
                               (file_id, user_id))
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise
        path = self.resolve_path(row['file_path'])
        if path is not None:
            path.unlink(missing_ok=True)
        return True

    def resolve_path(self, relative_path: str) -> Optional[Path]:
        storage_root = self.storage_root.resolve()
        project_root = storage_root.parent.parent
        candidate = (project_root / relative_path).resolve()
        try:
            candidate.relative_to(storage_root)
        except ValueError:
            return None
        return candidate
