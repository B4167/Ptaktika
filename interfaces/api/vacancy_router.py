from decimal import Decimal
import smtplib

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from pymysql import Connection, IntegrityError

from application.services.email_service import send_vacancy_application_notification
from application.services.session_service import SessionService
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
can_apply = Depends(require_permission(Permissions.VacancyApply))


class VacancyApplicationInput(BaseModel):
    resume_id: int = Field(gt=0)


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
def create_vacancy(vacancy: VacancyInput, user_id: int = can_write,
                   conn: Connection = Depends(mysql_conn)):
    return VacancyService(conn).create_vacancy(user_id, **vacancy.model_dump())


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


@router.post("/apply/{vacancy_id}", status_code=201, dependencies=[can_apply],
             summary="Откликнуться на вакансию")
def apply_to_vacancy(vacancy_id: int, application: VacancyApplicationInput,
                     user_id: int = can_apply,
                     conn: Connection = Depends(mysql_conn)):
    service = VacancyService(conn)
    try:
        application = service.create_application(vacancy_id, user_id, application.resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except IntegrityError as exc:
        if exc.args and exc.args[0] == 1062:
            raise HTTPException(status_code=409, detail="Вы уже откликались на эту вакансию")
        raise
    if application is None:
        raise HTTPException(status_code=404, detail="Active vacancy not found")

    try:
        email_status = send_vacancy_application_notification(
            recipient=application['owner_email'],
            applicant_user_id=user_id,
            applicant_login=application['applicant_login'],
            vacancy_title=application['vacancy_title'],
            resume_url=f'/api/resume/{application["resume_id"]}',
        )
        return {"application_id": application['application_id'], "vacancy_id": vacancy_id,
                "status": "applied", "email_status": email_status}
    except (OSError, smtplib.SMTPException) as exc:
        # Application is committed before SMTP is called: email failure must not lose it.
        return {"application_id": application['application_id'], "vacancy_id": vacancy_id,
                "status": "applied", "email_status": "failed",
                "email_error": str(exc)[:300]}


@router.get("/my_applications", dependencies=[can_apply], summary="Мои отклики на вакансии")
def get_my_vacancy_applications(user_id: int = can_apply,
                                conn: Connection = Depends(mysql_conn)):
    return {"applications": VacancyService(conn).get_applications_by_user(user_id)}


@router.delete("/delete_vacancy/{vacancy_id}", dependencies=[can_delete],
               summary="Физически удалить вакансию")
def delete_vacancy(vacancy_id: int, conn: Connection = Depends(mysql_conn)):
    if not VacancyService(conn).delete_vacancy(vacancy_id):
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return {"vacancy_id": vacancy_id, "deleted": True}
