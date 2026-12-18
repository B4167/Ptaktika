import json
import pymysql
from pymysql import Connection


class ResumeService:
    columns = """resume_id,user_id,full_name,phone,email,work_experience,skills,created_at,updated_at"""

    def __init__(self, conn: Connection):
        self.connection = conn

    def _decode(self, resume):
        if resume is None:
            return None
        for field in ('work_experience', 'skills'):
            if isinstance(resume[field], str):
                resume[field] = json.loads(resume[field])
        return resume

    def get_by_id(self, resume_id: int):
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(f"SELECT {self.columns} FROM resumes WHERE resume_id=%s", (resume_id,))
            return self._decode(cursor.fetchone())

    def get_by_user(self, user_id: int):
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(f"SELECT {self.columns} FROM resumes WHERE user_id=%s", (user_id,))
            return self._decode(cursor.fetchone())

    def get_all(self) -> list:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(f"SELECT {self.columns} FROM resumes ORDER BY updated_at DESC,resume_id DESC")
            return [self._decode(item) for item in cursor.fetchall()]

    def create(self, user_id: int, full_name: str, phone: str, email: str,
               work_experience: list, skills: list):
        with self.connection.cursor() as cursor:
            cursor.execute("""INSERT INTO resumes
                (user_id,full_name,phone,email,work_experience,skills)
                VALUES(%s,%s,%s,%s,%s,%s)""",
                (user_id, full_name, phone, email, json.dumps(work_experience, ensure_ascii=False),
                 json.dumps(skills, ensure_ascii=False)))
            resume_id = cursor.lastrowid
        self.connection.commit()
        return self.get_by_id(resume_id)

    def update(self, resume_id: int, user_id: int, full_name: str, phone: str, email: str,
               work_experience: list, skills: list):
        with self.connection.cursor() as cursor:
            cursor.execute("""UPDATE resumes SET full_name=%s,phone=%s,email=%s,
                work_experience=%s,skills=%s WHERE resume_id=%s AND user_id=%s""",
                (full_name, phone, email, json.dumps(work_experience, ensure_ascii=False),
                 json.dumps(skills, ensure_ascii=False), resume_id, user_id))
            changed = cursor.rowcount > 0
        self.connection.commit()
        return self.get_by_id(resume_id) if changed else None

    def delete(self, resume_id: int, user_id: int) -> bool:
        with self.connection.cursor() as cursor:
            cursor.execute("DELETE FROM resumes WHERE resume_id=%s AND user_id=%s", (resume_id, user_id))
            deleted = cursor.rowcount > 0
        self.connection.commit()
        return deleted
