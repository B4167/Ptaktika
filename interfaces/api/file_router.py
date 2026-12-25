from pathlib import Path
import mimetypes
import shutil
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from pymysql import Connection

from application.services.file_service import FileService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/file", tags=["files"])
can_read = Depends(require_permission(Permissions.FileRead))
can_write = Depends(require_permission(Permissions.FileWrite))
STORAGE_ROOT = Path(__file__).resolve().parents[2] / 'storage' / 'uploads'


def _download_url(request: Request, link_uuid: str) -> str:
    return f"{str(request.base_url).rstrip('/')}/api/file/download/{link_uuid}"


@router.get("/list", dependencies=[can_read], summary="Файлы текущего пользователя")
def list_files(user_id: int = can_read, conn: Connection = Depends(mysql_conn)):
    return {"files": FileService(conn, STORAGE_ROOT).get_for_user(user_id)}


@router.post("/upload", status_code=201, dependencies=[can_write], summary="Загрузить файл")
def upload_file(file: UploadFile = File(...), user_id: int = can_write,
                conn: Connection = Depends(mysql_conn)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="File name is required")
    STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
    service = FileService(conn, STORAGE_ROOT)
    relative_path, destination = service.allocate_path(file.filename, user_id)
    try:
        with destination.open('wb') as output:
            shutil.copyfileobj(file.file, output)
        metadata = service.save_metadata(file.filename, relative_path, user_id)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return metadata


@router.delete("/delete_file/{file_id}", summary="Удалить файл из базы и сервера")
def delete_file(file_id: int, user_id: int = can_write,
                conn: Connection = Depends(mysql_conn)):
    if not FileService(conn, STORAGE_ROOT).delete_file(file_id, user_id):
        raise HTTPException(status_code=404, detail="File not found")
    return {"file_id": file_id, "deleted": True}


@router.delete("/delete_link/{link_id}", summary="Удалить ссылку")
def delete_link(link_id: int, user_id: int = can_write,
                conn: Connection = Depends(mysql_conn)):
    if not FileService(conn, STORAGE_ROOT).delete_link(link_id, user_id):
        raise HTTPException(status_code=404, detail="Link not found")
    return {"link_id": link_id, "deleted": True}


@router.delete("/delete_links/{file_id}", summary="Удалить все ссылки файла")
def delete_links(file_id: int, user_id: int = can_write,
                 conn: Connection = Depends(mysql_conn)):
    deleted = FileService(conn, STORAGE_ROOT).delete_links_for_file(file_id, user_id)
    if deleted is None:
        raise HTTPException(status_code=404, detail="File not found")
    return {"file_id": file_id, "deleted": deleted}


@router.get("/get_links", summary="Ссылки текущего пользователя с фильтрами")
def get_links(request: Request,
              file_id: Optional[int] = Query(default=None, ge=1),
              link_type: Optional[str] = Query(default=None),
              user_id: int = can_read,
              conn: Connection = Depends(mysql_conn)):
    try:
        rows = FileService(conn, STORAGE_ROOT).get_links(user_id, file_id, link_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    result = []
    for row in rows:
        result.append({
            "link_id": row["link_id"],
            "file_id": row["file_id"],
            "link_uuid": row["link_uuid"],
            "url": _download_url(request, row["link_uuid"]),
            "one_time": bool(row["one_time"]),
            "download_count": row["download_count"],
            "created_at": row["created_at"],
            "used_at": row["used_at"],
            "expires_at": row["expires_at"],
            "status": row["status"],
        })
    return {"links": result}


@router.post("/create_one_time_link/{file_id}", summary="Создать одноразовую ссылку")
def create_one_time_link(file_id: int, request: Request,
                         user_id: int = can_write,
                         conn: Connection = Depends(mysql_conn)):
    link = FileService(conn, STORAGE_ROOT).create_link(file_id, user_id, one_time=True)
    if link is None:
        raise HTTPException(status_code=404, detail="File not found")
    return {"url": _download_url(request, link['uuid'])}


@router.post("/create_permanent_link/{file_id}", summary="Создать постоянную ссылку")
def create_permanent_link(file_id: int, request: Request,
                          user_id: int = can_write,
                          conn: Connection = Depends(mysql_conn)):
    link = FileService(conn, STORAGE_ROOT).create_link(file_id, user_id, one_time=False)
    if link is None:
        raise HTTPException(status_code=404, detail="File not found")
    return {"url": _download_url(request, link['uuid'])}


@router.post("/create_expiring_link/{file_id}", summary="Создать ссылку с ограниченным сроком")
def create_expiring_link(file_id: int, request: Request,
                         expires_in_minutes: int = Query(default=60, ge=1, le=525600),
                         one_time: bool = Query(default=False),
                         user_id: int = can_write,
                         conn: Connection = Depends(mysql_conn)):
    link = FileService(conn, STORAGE_ROOT).create_link(
        file_id, user_id, one_time=one_time, expires_in_minutes=expires_in_minutes)
    if link is None:
        raise HTTPException(status_code=404, detail="File not found")
    return {"url": _download_url(request, link['uuid']), "expires_at": link['expires_at']}


@router.get("/download/{link_uuid}", summary="Скачать файл по UUID")
def download_file(link_uuid: str, conn: Connection = Depends(mysql_conn)):
    service = FileService(conn, STORAGE_ROOT)
    row, status = service.consume_link(link_uuid)
    if status == 'not_found':
        raise HTTPException(status_code=404, detail="Link not found")
    if status == 'expired':
        raise HTTPException(status_code=410, detail="Link expired")
    if status == 'used':
        raise HTTPException(status_code=410, detail="One-time link already used")
    path = service.resolve_path(row['file_path'])
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    media_type = mimetypes.guess_type(row['file_name'])[0] or 'application/octet-stream'
    return FileResponse(path, filename=row['file_name'], media_type=media_type)
