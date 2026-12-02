"""Fixtures shared by the unit and the integration tests.

Every test gets its own empty in-memory database.
"""

import itertools
from datetime import date, datetime, timedelta

import pytest
from sqlmodel import Session

import clock
from database import Database
from models.booking_model import Booking
from models.class_model import FitnessClass
from models.enums import BookingStatus, PlanKind, UserRole
from models.membership_model import Membership
from models.plan_model import Plan
from models.user_model import User
from repositories.activity_repository import ActivityRepository
from repositories.booking_repository import BookingRepository
from repositories.class_cancellation_repository import ClassCancellationRepository
from repositories.class_repository import ClassRepository
from repositories.membership_repository import MembershipRepository
from repositories.payment_repository import PaymentRepository
from repositories.plan_repository import PlanRepository
from repositories.waitlist_repository import WaitlistRepository
from repositories.device_repository import DeviceRepository
from repositories.password_reset_repository import PasswordResetRepository
from repositories.user_repository import UserRepository
from security import hash_password
from services.avatar_storage import AvatarStorage
from services.booking_policy import BookingPolicy
from services.booking_service import BookingService
from services.membership_service import MembershipService
from services.notifier import Notifier
from services.payment_gateway import PaystackGateway
from services.reminder_service import ReminderService
from services.waitlist_service import WaitlistService
from services.class_service import ClassService
from services.fitness_service import FitnessService
from services.password_reset_service import PasswordResetService
from services.user_service import UserService
from tests.helpers import days_from_now

PASSWORD = "Password123"

# Hashing is deliberately slow, so do it once for the whole test run.
PASSWORD_HASH = hash_password(PASSWORD)


class RecordingNotifier(Notifier):
    """Collects the emails that would have been sent."""

    def __init__(self):
        super().__init__(email_sender=None)
        self.sent = []

    def _send(self, to, subject, lines):
        self.sent.append({"to": to, "subject": subject, "text": "\n".join(lines)})

    def subjects(self, to=None):
        return [m["subject"] for m in self.sent if to is None or m["to"] == to]


class FakeGateway(PaystackGateway):
    """Paystack without the internet. Call ``pay(reference, ...)`` to
    simulate the customer paying."""

    def __init__(self):
        super().__init__("sk_test_secret")
        self.initialized = []
        self.results = {}

    def initialize(self, email, amount_kobo, reference, callback_url, currency="NGN", metadata=None):
        self.initialized.append({"email": email, "amount": amount_kobo, "reference": reference})

        return f"https://pay.test/{reference}"

    def verify(self, reference):
        return self.results.get(
            reference,
            {"status": "abandoned", "amount": None, "currency": None}
        )

    def pay(self, reference, amount, currency="NGN", status="success"):
        self.results[reference] = {"status": status, "amount": amount, "currency": currency}


@pytest.fixture
def database():
    database = Database("sqlite://")
    database.create_tables()

    yield database

    database.engine.dispose()


@pytest.fixture
def session(database):
    with Session(database.engine) as session:
        yield session


@pytest.fixture
def user_repository(session):
    return UserRepository(session)


@pytest.fixture
def class_repository(session):
    return ClassRepository(session)


@pytest.fixture
def booking_repository(session):
    return BookingRepository(session)


@pytest.fixture
def avatar_storage(tmp_path):
    return AvatarStorage(tmp_path)


@pytest.fixture
def device_repository(session):
    return DeviceRepository(session)


@pytest.fixture
def activity_repository(session):
    return ActivityRepository(session)


@pytest.fixture
def user_service(
    user_repository, class_repository, booking_repository, avatar_storage
):
    return UserService(
        user_repository,
        class_repository,
        booking_repository,
        avatar_storage
    )


@pytest.fixture
def reset_repository(session):
    return PasswordResetRepository(session)


@pytest.fixture
def reset_service(user_repository, reset_repository):
    return PasswordResetService(user_repository, reset_repository)


@pytest.fixture
def fitness_service(device_repository, activity_repository):
    return FitnessService(device_repository, activity_repository)


@pytest.fixture
def set_now(monkeypatch):
    """Freeze the gym clock: set_now(datetime(2030, 1, 1, 17, 0))."""

    def _set_now(value: datetime):
        monkeypatch.setattr(clock, "now", lambda: value)

    return _set_now


@pytest.fixture
def plan_repository(session):
    return PlanRepository(session)


@pytest.fixture
def membership_repository(session):
    return MembershipRepository(session)


@pytest.fixture
def payment_repository(session):
    return PaymentRepository(session)


@pytest.fixture
def waitlist_repository(session):
    return WaitlistRepository(session)


@pytest.fixture
def cancellation_repository(session):
    return ClassCancellationRepository(session)


@pytest.fixture
def notifier():
    return RecordingNotifier()


@pytest.fixture
def gateway():
    return FakeGateway()


@pytest.fixture
def booking_service(
    booking_repository, user_repository, class_repository,
    membership_repository, cancellation_repository, waitlist_repository, notifier
):
    # Plans are optional here; tests that need them switch the policy on.
    service = BookingService(
        booking_repository,
        user_repository,
        class_repository,
        membership_repository,
        cancellation_repository,
        notifier,
        BookingPolicy(require_membership=False, cancel_hours=0)
    )
    service.waitlist = WaitlistService(
        waitlist_repository, class_repository, user_repository,
        booking_repository, service
    )

    return service


@pytest.fixture
def waitlist_service(booking_service):
    return booking_service.waitlist


@pytest.fixture
def class_service(
    class_repository, user_repository, booking_repository, cancellation_repository,
    waitlist_repository, membership_repository, notifier, booking_service
):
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


@pytest.fixture
def membership_service(
    plan_repository, membership_repository, payment_repository,
    user_repository, gateway, notifier
):
    return MembershipService(
        plan_repository, membership_repository, payment_repository,
        user_repository, gateway, notifier, "http://localhost:5173", "NGN"
    )


@pytest.fixture
def reminder_service(booking_repository, class_repository, user_repository, notifier):
    return ReminderService(booking_repository, class_repository, user_repository, notifier, 24)


@pytest.fixture
def make_plan(plan_repository):
    def _make_plan(
        name="Monthly 12", kind=PlanKind.MONTHLY, price_kobo=1_800_000,
        classes_included=12, duration_days=30, is_active=True
    ):
        return plan_repository.save(
            Plan(
                name=name, kind=PlanKind(kind).value, price_kobo=price_kobo,
                classes_included=classes_included, duration_days=duration_days,
                is_active=is_active
            )
        )

    return _make_plan


@pytest.fixture
def make_membership(membership_repository):
    def _make_membership(user, credits_total=10, start=None, end=None, name="Test plan"):
        today = date.today()

        return membership_repository.save(
            Membership(
                user_id=user.id, plan_name=name, credits_total=credits_total,
                credits_used=0, start_date=start or today,
                end_date=end or today + timedelta(days=29), source="manual",
                created_at=datetime.now()
            )
        )

    return _make_membership


@pytest.fixture
def avatar_storage(tmp_path):
    return AvatarStorage(tmp_path)


@pytest.fixture
def device_repository(session):
    return DeviceRepository(session)


@pytest.fixture
def activity_repository(session):
    return ActivityRepository(session)


@pytest.fixture
def user_service(
    user_repository, class_repository, booking_repository, avatar_storage
):
    return UserService(
        user_repository,
        class_repository,
        booking_repository,
        avatar_storage
    )


@pytest.fixture
def reset_repository(session):
    return PasswordResetRepository(session)


@pytest.fixture
def reset_service(user_repository, reset_repository):
    return PasswordResetService(user_repository, reset_repository)


@pytest.fixture
def fitness_service(device_repository, activity_repository):
    return FitnessService(device_repository, activity_repository)


@pytest.fixture
def set_now(monkeypatch):
    """Freeze the gym clock: set_now(datetime(2030, 1, 1, 17, 0))."""

    def _set_now(value: datetime):
        monkeypatch.setattr(clock, "now", lambda: value)

    return _set_now


@pytest.fixture
def make_user(user_repository):
    counter = itertools.count(1)

    def _make_user(role=UserRole.STUDENT, name=None, email=None):
        number = next(counter)

        return user_repository.save(
            User(
                name=name or f"User {number}",
                email=email or f"user{number}@gmail.com",
                hashed_password=PASSWORD_HASH,
                role=UserRole(role).value
            )
        )

    return _make_user


@pytest.fixture
def make_class(class_repository):
    def _make_class(
        title="Morning Yoga",
        capacity=10,
        instructor=None,
        start_time=None,
        end_time=None,
        days_of_week=None
    ):
        return class_repository.save(
            FitnessClass(
                title=title,
                capacity=capacity,
                instructor_id=None if instructor is None else instructor.id,
                start_time=start_time,
                end_time=end_time,
                days_of_week=days_of_week
            )
        )

    return _make_class


@pytest.fixture
def make_booking(booking_repository):
    def _make_booking(
        student,
        fitness_class,
        booking_date=None,
        status=BookingStatus.PENDING
    ):
        return booking_repository.save(
            Booking(
                student_id=student.id,
                fitness_class_id=fitness_class.id,
                booking_date=booking_date or days_from_now(1),
                status=BookingStatus(status).value
            )
        )

    return _make_booking
