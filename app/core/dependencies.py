from fastapi import Depends, HTTPException, status
from app.core.security import get_current_user
from app.db.models import User


# Универсальная проверка роли пользователя
def require_role(*roles: str):
    def role_checker(
        user: User = Depends(get_current_user)
    ) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточные права доступа"
            )
        return user

    return role_checker


# Проверка на то, админ ли или учитель пользователь
def require_moderator_or_admin(
    user: User = Depends(get_current_user),
) -> User:
    if user.role not in ("admin", "moderator"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only teacher or admin allowed"
        )
    return user