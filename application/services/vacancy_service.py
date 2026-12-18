import pymysql
from pymysql import Connection


class VacancyService:
    def __init__(self, conn: Connection):
        self.connection = conn

    @staticmethod
    def _columns():
        return """vacancy_id, vacancy_title, vacancy_description, vacancy_topic,
                  vacancy_salary_min, vacancy_salary_max, vacancy_location,
                  vacancy_is_archived, vacancy_created_at, vacancy_updated_at,
                  created_by_user_id"""

    def get_vacancies(self, topic: str | None = None, page: int = 1,
                      limit: int = 10, include_archived: bool = False) -> list:
        conditions = []
        values = []
        if not include_archived:
            conditions.append("vacancy_is_archived = 0")
        if topic:
            conditions.append("vacancy_topic = %s")
            values.append(topic)
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(
                f"SELECT {self._columns()} FROM vacancies{where} "
                "ORDER BY vacancy_created_at DESC, vacancy_id DESC LIMIT %s OFFSET %s",
                (*values, limit, (page - 1) * limit),
            )
            return list(cursor.fetchall())

    def get_vacancy_by_id(self, vacancy_id: int):
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(
                f"SELECT {self._columns()} FROM vacancies WHERE vacancy_id = %s",
                (vacancy_id,),
            )
            return cursor.fetchone()

    def create_vacancy(self, created_by_user_id: int, vacancy_title: str, vacancy_description: str,
                       vacancy_topic: str, vacancy_salary_min, vacancy_salary_max,
                       vacancy_location: str | None):
        with self.connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO vacancies
                   (created_by_user_id, vacancy_title, vacancy_description, vacancy_topic,
                    vacancy_salary_min, vacancy_salary_max, vacancy_location)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (created_by_user_id, vacancy_title, vacancy_description, vacancy_topic,
                 vacancy_salary_min, vacancy_salary_max, vacancy_location),
            )
            vacancy_id = cursor.lastrowid
        self.connection.commit()
        return self.get_vacancy_by_id(vacancy_id)

    def create_application(self, vacancy_id: int, user_id: int, resume_id: int) -> dict | None:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("""SELECT v.vacancy_id, v.vacancy_title, v.vacancy_is_archived,
                                      v.created_by_user_id, owner.user_email AS owner_email,
                                      applicant.user_login AS applicant_login
                               FROM vacancies v
                               JOIN users owner ON owner.user_id=v.created_by_user_id
                               JOIN users applicant ON applicant.user_id=%s
                               WHERE v.vacancy_id=%s""", (user_id, vacancy_id))
            vacancy = cursor.fetchone()
            if vacancy is None or vacancy['vacancy_is_archived']:
                return None
            if vacancy['created_by_user_id'] == user_id:
                raise ValueError("Нельзя откликнуться на собственную вакансию")
            cursor.execute("SELECT resume_id FROM resumes WHERE resume_id=%s AND user_id=%s",
                           (resume_id, user_id))
            if cursor.fetchone() is None:
                return None
            cursor.execute("INSERT INTO vacancy_applications (vacancy_id,user_id,resume_id) VALUES (%s,%s,%s)",
                           (vacancy_id, user_id, resume_id))
            application_id = cursor.lastrowid
        self.connection.commit()
        return {"application_id": application_id, **vacancy, "applicant_user_id": user_id, "resume_id": resume_id}

    def get_application_by_vacancy_and_user(self, vacancy_id: int, user_id: int):
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("""SELECT application_id,vacancy_id,user_id,applied_at
                               FROM vacancy_applications WHERE vacancy_id=%s AND user_id=%s""",
                           (vacancy_id, user_id))
            return cursor.fetchone()

    def get_applications_by_user(self, user_id: int) -> list:
        with self.connection.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("""SELECT a.application_id,a.vacancy_id,a.user_id,a.applied_at,
                                      v.vacancy_title,v.vacancy_topic,v.vacancy_is_archived
                               FROM vacancy_applications a
                               JOIN vacancies v ON v.vacancy_id=a.vacancy_id
                               WHERE a.user_id=%s ORDER BY a.applied_at DESC,a.application_id DESC""",
                           (user_id,))
            return list(cursor.fetchall())

    def update_vacancy(self, vacancy_id: int, vacancy_title: str,
                       vacancy_description: str, vacancy_topic: str,
                       vacancy_salary_min, vacancy_salary_max,
                       vacancy_location: str | None):
        if self.get_vacancy_by_id(vacancy_id) is None:
            return None
        with self.connection.cursor() as cursor:
            cursor.execute(
                """UPDATE vacancies SET vacancy_title=%s, vacancy_description=%s,
                   vacancy_topic=%s, vacancy_salary_min=%s, vacancy_salary_max=%s,
                   vacancy_location=%s WHERE vacancy_id=%s""",
                (vacancy_title, vacancy_description, vacancy_topic,
                 vacancy_salary_min, vacancy_salary_max, vacancy_location, vacancy_id),
            )
        self.connection.commit()
        return self.get_vacancy_by_id(vacancy_id)

    def get_vacancy_owner_id(self, vacancy_id: int):
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT created_by_user_id FROM vacancies WHERE vacancy_id=%s", (vacancy_id,))
            row = cursor.fetchone()
            return row[0] if row else None

    def archive_vacancy(self, vacancy_id: int) -> bool:
        with self.connection.cursor() as cursor:
            cursor.execute("UPDATE vacancies SET vacancy_is_archived=1 WHERE vacancy_id=%s AND vacancy_is_archived=0",
                           (vacancy_id,))
            archived = cursor.rowcount > 0
        self.connection.commit()
        return archived

    def delete_vacancy(self, vacancy_id: int) -> bool:
        with self.connection.cursor() as cursor:
            cursor.execute("DELETE FROM vacancies WHERE vacancy_id=%s", (vacancy_id,))
            deleted = cursor.rowcount > 0
        self.connection.commit()
        return deleted
