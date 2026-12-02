from enum import StrEnum


class UserRole(StrEnum):
    STUDENT = "student"
    INSTRUCTOR = "instructor"
    ADMIN = "admin"


class BookingStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    CANCELLED = "cancelled"
    # Set automatically once the session is over:
    COMPLETED = "completed"  # was accepted
    EXPIRED = "expired"      # was never approved


# A booking in one of these states occupies a seat in the class.
ACTIVE_BOOKING_STATUSES = (
    BookingStatus.PENDING,
    BookingStatus.ACCEPTED
)


class DeviceKind(StrEnum):
    PHONE = "phone"
    WATCH = "watch"
    TRACKER = "tracker"


class PlanKind(StrEnum):
    MONTHLY = "monthly"  # valid for a period (unlimited or a set number of classes)
    PACK = "pack"        # a bundle of class credits that lasts a while


class PaymentStatus(StrEnum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
