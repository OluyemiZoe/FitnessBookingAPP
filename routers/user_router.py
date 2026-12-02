from fastapi import APIRouter, UploadFile, status

from config import MAX_AVATAR_BYTES
from dependencies import CurrentUser, UserServiceDep
from models.enums import UserRole
from schemas.user_schema import (
    AdminUserCreate,
    InstructorRead,
    UserRead,
    UserUpdate
)

router = APIRouter(tags=["Users"])


@router.get("/users/me", response_model=UserRead)
def get_me(current_user: CurrentUser):
    return current_user


@router.post("/users/me/avatar", response_model=UserRead)
def upload_avatar(
    file: UploadFile,
    current_user: CurrentUser,
    user_service: UserServiceDep
):
    """Upload a JPEG, PNG or WebP profile picture (max 2 MB)."""

    # Read one byte more than allowed so an oversized file is detected
    # without loading all of it.
    content = file.file.read(MAX_AVATAR_BYTES + 1)

    return user_service.set_avatar(current_user, content)


@router.delete("/users/me/avatar", response_model=UserRead)
def remove_avatar(current_user: CurrentUser, user_service: UserServiceDep):
    return user_service.remove_avatar(current_user)


@router.get("/instructors", response_model=list[InstructorRead])
def list_instructors(user_service: UserServiceDep):
    """Public list of instructors (names only) for the class catalogue."""

    return user_service.list_instructors()


@router.post(
    "/users",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED
)
def create_user(
    payload: AdminUserCreate,
    current_user: CurrentUser,
    user_service: UserServiceDep
):
    """Admin only: create an account with any role."""

    return user_service.create_user(
        current_user,
        payload.name,
        payload.email,
        payload.password,
        payload.role
    )


@router.get("/users", response_model=list[UserRead])
def list_users(
    current_user: CurrentUser,
    user_service: UserServiceDep,
    role: UserRole | None = None
):
    """Admin only: list all users, optionally filtered by role."""

    return user_service.list_users(current_user, role)


@router.get("/users/{user_id}", response_model=UserRead)
def get_user(
    user_id: int,
    current_user: CurrentUser,
    user_service: UserServiceDep
):
    return user_service.get_user(current_user, user_id)


@router.patch("/users/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    payload: UserUpdate,
    current_user: CurrentUser,
    user_service: UserServiceDep
):
    return user_service.update_user(
        current_user,
        user_id,
        name=payload.name,
        email=payload.email,
        password=payload.password,
        current_password=payload.current_password,
        role=payload.role
    )


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current_user: CurrentUser,
    user_service: UserServiceDep
):
    """Admin only."""

    user_service.delete_user(current_user, user_id)
