from pathlib import Path
import mimetypes
import shutil

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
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


@router.get("/download/{link_uuid}", summary="Скачать файл по UUID")
def download_file(link_uuid: str, conn: Connection = Depends(mysql_conn)):
    service = FileService(conn, STORAGE_ROOT)
    row, status = service.consume_link(link_uuid)
    if status == 'not_found':
        raise HTTPException(status_code=404, detail="Link not found")
    if status == 'used':
        raise HTTPException(status_code=410, detail="One-time link already used")
    path = service.resolve_path(row['file_path'])
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    media_type = mimetypes.guess_type(row['file_name'])[0] or 'application/octet-stream'
    return FileResponse(path, filename=row['file_name'], media_type=media_type)
