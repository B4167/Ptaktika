import pymysql
from pymysql import Connection


class VacancyService:
    def __init__(self, conn: Connection):
        self.connection = conn

    @staticmethod
    def _columns():
        return """vacancy_id, vacancy_title, vacancy_description, vacancy_topic,
                  vacancy_salary_min, vacancy_salary_max, vacancy_location,
                  vacancy_is_archived, vacancy_created_at, vacancy_updated_at"""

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

    def create_vacancy(self, vacancy_title: str, vacancy_description: str,
                       vacancy_topic: str, vacancy_salary_min, vacancy_salary_max,
                       vacancy_location: str | None):
        with self.connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO vacancies
                   (vacancy_title, vacancy_description, vacancy_topic,
                    vacancy_salary_min, vacancy_salary_max, vacancy_location)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (vacancy_title, vacancy_description, vacancy_topic,
                 vacancy_salary_min, vacancy_salary_max, vacancy_location),
            )
            vacancy_id = cursor.lastrowid
        self.connection.commit()
        return self.get_vacancy_by_id(vacancy_id)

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
