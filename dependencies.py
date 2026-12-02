"""FastAPI dependencies: database session, repositories, services, auth.

Everything is built per request from one shared database session, so all the
repositories used by a request take part in the same transaction. Tests swap
the whole database by overriding ``get_session``.
"""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from config import settings
from database import database
from google_auth import GoogleTokenVerifier, google_verifier
from models.user_model import User
from repositories.activity_repository import ActivityRepository
from repositories.booking_repository import BookingRepository
from repositories.class_cancellation_repository import ClassCancellationRepository
from repositories.membership_repository import MembershipRepository
from repositories.payment_repository import PaymentRepository
from repositories.plan_repository import PlanRepository
from repositories.waitlist_repository import WaitlistRepository
from repositories.class_repository import ClassRepository
from repositories.password_reset_repository import PasswordResetRepository
from repositories.device_repository import DeviceRepository
from repositories.user_repository import UserRepository
from services.avatar_storage import AvatarStorage
from services.booking_policy import BookingPolicy
from services.membership_service import MembershipService
from services.notifier import Notifier
from services.payment_gateway import PaystackGateway
from services.waitlist_service import WaitlistService
from services.booking_service import BookingService
from services.class_service import ClassService
from services.email_service import EmailSender
from services.password_reset_service import PasswordResetService
from services.fitness_service import FitnessService
from services.user_service import UserService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def get_session() -> Iterator[Session]:
    yield from database.get_session()


SessionDep = Annotated[Session, Depends(get_session)]


_avatar_storage = AvatarStorage(settings.media_dir)


def get_avatar_storage() -> AvatarStorage:
    return _avatar_storage


def get_google_verifier() -> GoogleTokenVerifier:
    # Tests replace this with a fake so no real Google token is needed.
    return google_verifier


_email_sender = EmailSender.from_settings(settings)


def get_email_sender() -> EmailSender:
    # Tests replace this with a fake so no real email is sent.
    return _email_sender


# Booking / payment emails are sent on a small background thread pool.
_notifier = Notifier(_email_sender, ThreadPoolExecutor(max_workers=2), settings.app_name)
_payment_gateway = PaystackGateway(settings.paystack_secret_key)


def get_notifier() -> Notifier:
    return _notifier


def get_payment_gateway() -> PaystackGateway:
    # Tests replace this with a fake so no real payment is made.
    return _payment_gateway


def get_booking_policy() -> BookingPolicy:
    return BookingPolicy.from_settings()


def get_plan_repository(session: SessionDep) -> PlanRepository:
    return PlanRepository(session)


def get_membership_repository(session: SessionDep) -> MembershipRepository:
    return MembershipRepository(session)


def get_payment_repository(session: SessionDep) -> PaymentRepository:
    return PaymentRepository(session)


def get_waitlist_repository(session: SessionDep) -> WaitlistRepository:
    return WaitlistRepository(session)


def get_cancellation_repository(session: SessionDep) -> ClassCancellationRepository:
    return ClassCancellationRepository(session)


def get_device_repository(session: SessionDep) -> DeviceRepository:
    return DeviceRepository(session)


def get_activity_repository(session: SessionDep) -> ActivityRepository:
    return ActivityRepository(session)


def get_user_repository(session: SessionDep) -> UserRepository:
    return UserRepository(session)


def get_class_repository(session: SessionDep) -> ClassRepository:
    return ClassRepository(session)


def get_booking_repository(session: SessionDep) -> BookingRepository:
    return BookingRepository(session)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]
ClassRepositoryDep = Annotated[ClassRepository, Depends(get_class_repository)]
BookingRepositoryDep = Annotated[
    BookingRepository,
    Depends(get_booking_repository)
]


AvatarStorageDep = Annotated[AvatarStorage, Depends(get_avatar_storage)]
GoogleVerifierDep = Annotated[GoogleTokenVerifier, Depends(get_google_verifier)]
DeviceRepositoryDep = Annotated[DeviceRepository, Depends(get_device_repository)]
ActivityRepositoryDep = Annotated[
    ActivityRepository,
    Depends(get_activity_repository)
]


def get_user_service(
    user_repository: UserRepositoryDep,
    class_repository: ClassRepositoryDep,
    booking_repository: BookingRepositoryDep,
    avatar_storage: AvatarStorageDep
) -> UserService:
    return UserService(
        user_repository,
        class_repository,
        booking_repository,
        avatar_storage
    )


def get_password_reset_service(
    user_repository: UserRepositoryDep,
    session: SessionDep
) -> PasswordResetService:
    return PasswordResetService(user_repository, PasswordResetRepository(session))


def get_fitness_service(
    device_repository: DeviceRepositoryDep,
    activity_repository: ActivityRepositoryDep
) -> FitnessService:
    return FitnessService(device_repository, activity_repository)


PlanRepositoryDep = Annotated[PlanRepository, Depends(get_plan_repository)]
MembershipRepositoryDep = Annotated[
    MembershipRepository,
    Depends(get_membership_repository)
]
PaymentRepositoryDep = Annotated[PaymentRepository, Depends(get_payment_repository)]
WaitlistRepositoryDep = Annotated[WaitlistRepository, Depends(get_waitlist_repository)]
CancellationRepositoryDep = Annotated[
    ClassCancellationRepository,
    Depends(get_cancellation_repository)
]
NotifierDep = Annotated[Notifier, Depends(get_notifier)]
PaymentGatewayDep = Annotated[PaystackGateway, Depends(get_payment_gateway)]
BookingPolicyDep = Annotated[BookingPolicy, Depends(get_booking_policy)]


def get_booking_service(
    booking_repository: BookingRepositoryDep,
    user_repository: UserRepositoryDep,
    class_repository: ClassRepositoryDep,
    membership_repository: MembershipRepositoryDep,
    cancellation_repository: CancellationRepositoryDep,
    waitlist_repository: WaitlistRepositoryDep,
    notifier: NotifierDep,
    policy: BookingPolicyDep
) -> BookingService:
    service = BookingService(
        booking_repository,
        user_repository,
        class_repository,
        membership_repository,
        cancellation_repository,
        notifier,
        policy
    )

    # The waitlist needs the booking service (to book people in) and the
    # booking service needs the waitlist (to offer freed seats): tie them here.
    service.waitlist = WaitlistService(
        waitlist_repository,
        class_repository,
        user_repository,
        booking_repository,
        service
    )

    return service


BookingServiceDep = Annotated[BookingService, Depends(get_booking_service)]


def get_class_service(
    class_repository: ClassRepositoryDep,
    user_repository: UserRepositoryDep,
    booking_repository: BookingRepositoryDep,
    cancellation_repository: CancellationRepositoryDep,
    waitlist_repository: WaitlistRepositoryDep,
    membership_repository: MembershipRepositoryDep,
    notifier: NotifierDep,
    booking_service: BookingServiceDep
) -> ClassService:
    service = ClassService(
        class_repository,
        user_repository,
        booking_repository,
        cancellation_repository,
        waitlist_repository,
        membership_repository,
        notifier
    )
    service.waitlist = booking_service.waitlist

    return service


def get_waitlist_service(booking_service: BookingServiceDep) -> WaitlistService:
    return booking_service.waitlist


def get_membership_service(
    plan_repository: PlanRepositoryDep,
    membership_repository: MembershipRepositoryDep,
    payment_repository: PaymentRepositoryDep,
    user_repository: UserRepositoryDep,
    gateway: PaymentGatewayDep,
    notifier: NotifierDep
) -> MembershipService:
    return MembershipService(
        plan_repository,
        membership_repository,
        payment_repository,
        user_repository,
        gateway,
        notifier,
        settings.frontend_url,
        settings.currency
    )


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
ClassServiceDep = Annotated[ClassService, Depends(get_class_service)]
WaitlistServiceDep = Annotated[WaitlistService, Depends(get_waitlist_service)]
MembershipServiceDep = Annotated[MembershipService, Depends(get_membership_service)]
FitnessServiceDep = Annotated[FitnessService, Depends(get_fitness_service)]
EmailSenderDep = Annotated[EmailSender, Depends(get_email_sender)]
PasswordResetServiceDep = Annotated[
    PasswordResetService,
    Depends(get_password_reset_service)
]


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    user_service: UserServiceDep
) -> User:
    """The logged-in user, taken from the ``Authorization: Bearer`` token.

    The role is read from the database on every request, so a role change
    takes effect immediately and never trusts what the client sends.
    """

    return user_service.get_user_from_token(token)


CurrentUser = Annotated[User, Depends(get_current_user)]
