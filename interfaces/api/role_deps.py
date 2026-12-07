from fastapi import Cookie, HTTPException

from domain.user.roles import UserRoles
from infrastructure.db.mysql import get_async_conn
from application.services.session_service import SessionService
from application.services.role_service import RoleService


def require_role(*roles: UserRoles):
    if not roles or any(not isinstance(role, UserRoles) for role in roles):
        raise ValueError("require_role ожидает хотя бы один элемент UserRoles")
    role_ids = [role.value for role in roles]

    def dependency(session_id: str | None = Cookie(default=None, alias="session_id")) -> str:
        if session_id is None:
            raise HTTPException(status_code=401, detail="user is not logged in")

        with get_async_conn() as conn:
            user_id = SessionService(conn).get_user_id_by_session_id(session_id)
            if user_id is None:
                raise HTTPException(status_code=401, detail="invalid session_id")

            if not RoleService(conn).user_has_any_role(user_id, role_ids):
                raise HTTPException(status_code=403, detail="У вас нет доступа к этому ресурсу")

            return session_id

    return dependency