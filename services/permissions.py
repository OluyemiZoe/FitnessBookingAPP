from exceptions import PermissionDeniedError
from models.enums import UserRole
from models.user_model import User


def is_admin(user: User) -> bool:
    return user.role == UserRole.ADMIN


def ensure_admin(user: User) -> None:
    if not is_admin(user):
        raise PermissionDeniedError("Admin access required")
