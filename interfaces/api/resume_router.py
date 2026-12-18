from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.resume_service import ResumeService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/resume", tags=["resumes"])
can_read = Depends(require_permission(Permissions.ResumeRead))


class WorkExperience(BaseModel):
    period: str = Field(min_length=1, max_length=100)
    position: str = Field(min_length=1, max_length=255)
    responsibilities: str = Field(min_length=1)


class ResumeInput(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    phone: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=3, max_length=255)
    work_experience: list[WorkExperience] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list, max_length=100)


@router.post("/create", status_code=201, summary="Создать резюме")
def create_resume(resume: ResumeInput, user_id: int = Depends(require_permission(Permissions.ResumeWrite)),
                  conn: Connection = Depends(mysql_conn)):
    service = ResumeService(conn)
    if service.get_by_user(user_id):
        raise HTTPException(status_code=409, detail="У пользователя уже есть резюме")
    return service.create(user_id, resume.full_name, resume.phone, resume.email,
                          [item.model_dump() for item in resume.work_experience], resume.skills)


@router.get("/all", dependencies=[can_read], summary="Получить все резюме")
def get_all_resumes(conn: Connection = Depends(mysql_conn)):
    return {"resumes": ResumeService(conn).get_all()}


@router.get("/{resume_id}", dependencies=[can_read], summary="Получить резюме по ID")
def get_resume(resume_id: int, conn: Connection = Depends(mysql_conn)):
    resume = ResumeService(conn).get_by_id(resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


@router.put("/{resume_id}", summary="Обновить своё резюме")
def update_resume(resume_id: int, resume: ResumeInput,
                  user_id: int = Depends(require_permission(Permissions.ResumeUpdate)),
                  conn: Connection = Depends(mysql_conn)):
    updated = ResumeService(conn).update(
        resume_id, user_id, resume.full_name, resume.phone, resume.email,
        [item.model_dump() for item in resume.work_experience], resume.skills)
    if updated is None:
        raise HTTPException(status_code=404, detail="Resume not found or not owned by user")
    return updated


@router.delete("/{resume_id}", summary="Удалить своё резюме")
def delete_resume(resume_id: int,
                  user_id: int = Depends(require_permission(Permissions.ResumeDelete)),
                  conn: Connection = Depends(mysql_conn)):
    if not ResumeService(conn).delete(resume_id, user_id):
        raise HTTPException(status_code=404, detail="Resume not found or not owned by user")
    return {"resume_id": resume_id, "deleted": True}
