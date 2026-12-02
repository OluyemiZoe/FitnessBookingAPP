import secrets
from functools import cache

from sqlalchemy.exc import IntegrityError

from config import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH
from exceptions import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError
)
from models.enums import UserRole
from models.user_model import User
from security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password
)
from services.permissions import ensure_admin, is_admin


@cache
def _dummy_hash() -> str:
    # Verified against when an email is unknown, so a login attempt takes
    # about the same time whether or not the account exists.
    return hash_password("not-a-real-password")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def validate_password(password: str) -> None:
    """The password rules, shared by sign-up, profile and password reset."""

    if not password or len(password) < MIN_PASSWORD_LENGTH:
        raise BadRequestError(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters"
        )

    if len(password) > MAX_PASSWORD_LENGTH:
        raise BadRequestError(
            f"Password must be at most {MAX_PASSWORD_LENGTH} characters"
        )


class UserService:

    def __init__(
        self,
        user_repository,
        class_repository,
        booking_repository,
        avatar_storage=None
    ):
        self.user_repository = user_repository
        self.class_repository = class_repository
        self.booking_repository = booking_repository
        self.avatar_storage = avatar_storage

    # ------------------------------------------------------------------
    # Account creation
    # ------------------------------------------------------------------

    def register(self, name: str, email: str, password: str) -> User:
        """Public sign-up. New accounts are always students."""

        return self.create_account(name, email, password, UserRole.STUDENT)

    def create_user(
        self,
        actor: User,
        name: str,
        email: str,
        password: str,
        role: UserRole | str = UserRole.STUDENT
    ) -> User:
        """Admin-only creation of an account with any role."""

        ensure_admin(actor)

        return self.create_account(name, email, password, role)

    def ensure_admin_exists(
        self,
        name: str,
        email: str,
        password: str
    ) -> User | None:
        """Create the first admin if the system has none yet."""

        if self.user_repository.count_by_role(UserRole.ADMIN.value) > 0:
            return None

        return self.create_account(name, email, password, UserRole.ADMIN)

    def create_account(
        self,
        name: str,
        email: str,
        password: str,
        role: UserRole | str
    ) -> User:
        """Create an account with no permission check.

        Trusted entry point for code that is not an API request (sign-up,
        first-admin bootstrap, the command-line script). API code that acts
        on behalf of a user must go through ``create_user`` instead.
        """

        role = self._parse_role(role)
        name = self._clean_name(name)
        email = normalize_email(email)
        self._validate_password(password)

        if self.user_repository.find_by_email(email) is not None:
            raise ConflictError("Email already registered")

        user = User(
            name=name,
            email=email,
            hashed_password=hash_password(password),
            role=role.value
        )

        try:
            return self.user_repository.save(user)
        except IntegrityError as error:
            # Two sign-ups with the same email raced each other.
            raise ConflictError("Email already registered") from error

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    def login(self, email: str, password: str) -> tuple[User, str]:
        """Check the credentials and return the user with an access token."""

        user = self.user_repository.find_by_email(normalize_email(email))

        if user is None:
            verify_password(password, _dummy_hash())
            raise AuthenticationError("Invalid email or password")

        if not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")

        return user, create_access_token(user.id)

    def login_with_google(self, claims: dict) -> tuple[User, str]:
        """Log in (or sign up) with the verified claims from Google.

        * Known Google account: log in.
        * Same email already registered: link the Google account to it.
        * Otherwise: create a new student account.
        """

        google_id = claims["sub"]
        email = normalize_email(claims["email"])
        picture = claims.get("picture")

        user = self.user_repository.find_by_google_id(google_id)

        if user is None:
            user = self.user_repository.find_by_email(email)

            if user is not None:
                user.google_id = google_id

                if not user.avatar_url and picture:
                    user.avatar_url = picture

                user = self.user_repository.save(user)
            else:
                name = (claims.get("name") or email.split("@")[0]).strip()

                # Google users have no password; store a random unusable one.
                user = self.user_repository.save(
                    User(
                        name=name,
                        email=email,
                        hashed_password=hash_password(secrets.token_urlsafe(32)),
                        role=UserRole.STUDENT.value,
                        google_id=google_id,
                        avatar_url=picture
                    )
                )

        return user, create_access_token(user.id)

    def get_user_from_token(self, token: str) -> User:
        user_id = decode_access_token(token)

        if user_id is None:
            raise AuthenticationError("Invalid or expired token")

        user = self.user_repository.find_by_id(user_id)

        if user is None:
            raise AuthenticationError("Invalid or expired token")

        return user

    # ------------------------------------------------------------------
    # Reading
    # ------------------------------------------------------------------

    def get_user_by_id(self, user_id: int) -> User | None:
        return self.user_repository.find_by_id(user_id)

    def get_user(self, actor: User, user_id: int) -> User:
        """A user can read their own account; an admin can read any."""

        if not is_admin(actor) and actor.id != user_id:
            raise PermissionDeniedError("You can only view your own account")

        user = self.user_repository.find_by_id(user_id)

        if user is None:
            raise NotFoundError("User not found")

        return user

    def list_users(
        self,
        actor: User,
        role: UserRole | str | None = None
    ) -> list[User]:
        ensure_admin(actor)

        role_value = None if role is None else self._parse_role(role).value

        return self.user_repository.find_all(role_value)

    def list_instructors(self) -> list[User]:
        return self.user_repository.find_all(UserRole.INSTRUCTOR.value)

    # ------------------------------------------------------------------
    # Profile picture
    # ------------------------------------------------------------------

    def set_avatar(self, actor: User, content: bytes) -> User:
        url = self.avatar_storage.save(actor.id, content)
        old_url = actor.avatar_url

        actor.avatar_url = url
        saved = self.user_repository.save(actor)

        self.avatar_storage.delete(old_url)

        return saved

    def remove_avatar(self, actor: User) -> User:
        old_url = actor.avatar_url

        actor.avatar_url = None
        saved = self.user_repository.save(actor)

        if self.avatar_storage is not None:
            self.avatar_storage.delete(old_url)

        return saved

    # ------------------------------------------------------------------
    # Updating and deleting
    # ------------------------------------------------------------------

    def update_user(
        self,
        actor: User,
        user_id: int,
        name: str | None = None,
        email: str | None = None,
        password: str | None = None,
        current_password: str | None = None,
        role: UserRole | str | None = None
    ) -> User:
        """Partial update. Only the fields that are given are changed.

        Users may edit their own name, email and password. Only admins can
        edit other accounts or change a role.
        """

        admin = is_admin(actor)

        if not admin and actor.id != user_id:
            raise PermissionDeniedError("You can only update your own account")

        user = self.user_repository.find_by_id(user_id)

        if user is None:
            raise NotFoundError("User not found")

        # ---- validate everything first, change nothing yet ----
        new_name = None if name is None else self._clean_name(name)

        new_email = None
        if email is not None:
            new_email = normalize_email(email)

            if new_email != user.email:
                existing = self.user_repository.find_by_email(new_email)

                if existing is not None and existing.id != user.id:
                    raise ConflictError("Email already registered")

        new_password_hash = None
        if password is not None:
            self._validate_password(password)

            # Changing your own password needs the current one.
            if actor.id == user.id:
                if (
                    not current_password
                    or not verify_password(
                        current_password,
                        user.hashed_password
                    )
                ):
                    raise BadRequestError("Current password is incorrect")

            new_password_hash = hash_password(password)

        new_role = None
        if role is not None:
            new_role = self._parse_role(role)

            if new_role != user.role:
                if not admin:
                    raise PermissionDeniedError(
                        "Only an admin can change roles"
                    )

                if (
                    user.role == UserRole.ADMIN
                    and self.user_repository.count_by_role(
                        UserRole.ADMIN.value
                    ) <= 1
                ):
                    raise ConflictError("Cannot remove the last admin")

        # ---- apply ----
        if new_name is not None:
            user.name = new_name

        if new_email is not None:
            user.email = new_email

        if new_password_hash is not None:
            user.hashed_password = new_password_hash

        if new_role is not None and new_role != user.role:
            if user.role == UserRole.INSTRUCTOR:
                # They no longer teach: free their classes in the same commit.
                self.class_repository.unassign_instructor(
                    user.id,
                    commit=False
                )

            user.role = new_role.value

        try:
            return self.user_repository.save(user)
        except IntegrityError as error:
            raise ConflictError("Email already registered") from error

    def delete_user(self, actor: User, user_id: int) -> None:
        ensure_admin(actor)

        if actor.id == user_id:
            raise BadRequestError("You cannot delete your own account")

        user = self.user_repository.find_by_id(user_id)

        if user is None:
            raise NotFoundError("User not found")

        # One transaction: either everything related goes, or nothing does.
        self.booking_repository.delete_by_student(user_id, commit=False)
        self.class_repository.unassign_instructor(user_id, commit=False)
        self.user_repository.delete(user_id)

        if self.avatar_storage is not None:
            self.avatar_storage.delete(user.avatar_url)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_role(role: UserRole | str) -> UserRole:
        try:
            return UserRole(role)
        except ValueError as error:
            raise BadRequestError(
                "Role must be student, instructor or admin"
            ) from error

    @staticmethod
    def _clean_name(name: str) -> str:
        name = (name or "").strip()

        if not name:
            raise BadRequestError("Name cannot be empty")

        return name

    @staticmethod
    def _validate_password(password: str) -> None:
        validate_password(password)
