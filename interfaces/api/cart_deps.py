from fastapi import Cookie, HTTPException

from infrastructure.db.mysql import get_async_conn
from application.services.session_service import SessionService


def get_current_user_id(session_id: str | None = Cookie(default=None, alias="session_id")) -> int:
    if session_id is None:
        raise HTTPException(status_code=401, detail="Пользователь не авторизован")

    with get_async_conn() as conn:
        user_id = SessionService(conn).get_user_id_by_session_id(session_id)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Пользователь не авторизован")

        return user_id