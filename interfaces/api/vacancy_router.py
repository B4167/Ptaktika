from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from pymysql import Connection

from application.services.vacancy_service import VacancyService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/vacancy", tags=["vacancies"])
can_read = Depends(require_permission(Permissions.VacancyRead))
can_write = Depends(require_permission(Permissions.VacancyWrite))
can_update = Depends(require_permission(Permissions.VacancyUpdate))
can_archive = Depends(require_permission(Permissions.VacancyArchive))
can_delete = Depends(require_permission(Permissions.VacancyDelete))


class VacancyInput(BaseModel):
    vacancy_title: str = Field(min_length=1, max_length=255)
    vacancy_description: str = Field(min_length=1)
    vacancy_topic: str = Field(min_length=1, max_length=100)
    vacancy_salary_min: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    vacancy_salary_max: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    vacancy_location: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validate_salary_range(self):
        if (self.vacancy_salary_min is not None and self.vacancy_salary_max is not None
                and self.vacancy_salary_max < self.vacancy_salary_min):
            raise ValueError("vacancy_salary_max must be greater than or equal to vacancy_salary_min")
        return self


@router.get("/get_vacancies", dependencies=[can_read], summary="Получить вакансии")
def get_vacancies(topic: str | None = Query(default=None, min_length=1, max_length=100),
                  page: int = Query(default=1, ge=1),
                  limit: int = Query(default=10, ge=1, le=100),
                  include_archived: bool = Query(default=False),
                  conn: Connection = Depends(mysql_conn)):
    service = VacancyService(conn)
    return {"vacancies": service.get_vacancies(topic, page, limit, include_archived),
            "topic": topic, "page": page, "limit": limit,
            "include_archived": include_archived}


@router.get("/get_vacancy_by_id/{vacancy_id}", dependencies=[can_read],
            summary="Получить вакансию по ID")
def get_vacancy(vacancy_id: int, conn: Connection = Depends(mysql_conn)):
    vacancy = VacancyService(conn).get_vacancy_by_id(vacancy_id)
    if vacancy is None:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return vacancy


@router.post("/create_vacancy", status_code=201, dependencies=[can_write],
             summary="Создать вакансию")
def create_vacancy(vacancy: VacancyInput, conn: Connection = Depends(mysql_conn)):
    return VacancyService(conn).create_vacancy(**vacancy.model_dump())


@router.put("/update_vacancy/{vacancy_id}", dependencies=[can_update],
            summary="Обновить вакансию")
def update_vacancy(vacancy_id: int, vacancy: VacancyInput,
                   conn: Connection = Depends(mysql_conn)):
    updated = VacancyService(conn).update_vacancy(vacancy_id, **vacancy.model_dump())
    if updated is None:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return updated


@router.post("/archive_vacancy/{vacancy_id}", dependencies=[can_archive],
             summary="Перенести вакансию в архив")
def archive_vacancy(vacancy_id: int, conn: Connection = Depends(mysql_conn)):
    if not VacancyService(conn).archive_vacancy(vacancy_id):
        raise HTTPException(status_code=404, detail="Vacancy not found or already archived")
    return {"vacancy_id": vacancy_id, "archived": True}


@router.delete("/delete_vacancy/{vacancy_id}", dependencies=[can_delete],
               summary="Физически удалить вакансию")
def delete_vacancy(vacancy_id: int, conn: Connection = Depends(mysql_conn)):
    if not VacancyService(conn).delete_vacancy(vacancy_id):
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return {"vacancy_id": vacancy_id, "deleted": True}
