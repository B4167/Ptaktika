from pathlib import Path
import shutil

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pymysql import Connection

from application.services.file_service import FileService
from domain.roles.permissions import Permissions
from infrastructure.db.mysql import mysql_conn
from .role_deps import require_permission

router = APIRouter(prefix="/file", tags=["files"])
can_read = Depends(require_permission(Permissions.FileRead))
can_write = Depends(require_permission(Permissions.FileWrite))
STORAGE_ROOT = Path(__file__).resolve().parents[2] / 'storage' / 'uploads'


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
