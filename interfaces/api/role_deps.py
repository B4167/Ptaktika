from fastapi import Cookie, HTTPException

from infrastructure.db.mysql import get_async_conn
from application.services.session_service import SessionService
from application.services.role_service import RoleService


def require_role(role_name: str):
    def dependency(session_id: str | None = Cookie(default=None, alias="session_id")) -> str:
        if session_id is None:
            raise HTTPException(status_code=401, detail="user is not logged in")

        with get_async_conn() as conn:
            user_id = SessionService(conn).get_user_id_by_session_id(session_id)
            if user_id is None:
                raise HTTPException(status_code=401, detail="invalid session_id")

            if not RoleService(conn).user_has_role(user_id, role_name):
                raise HTTPException(status_code=403, detail="У вас нет доступа к этому ресурсу")

            return session_id

    return dependency