from datetime import date

from models.booking_model import Booking
from models.enums import BookingStatus, UserRole
from models.user_model import User


def test_user_defaults_to_student():
    user = User(
        name="Sharon Lucy",
        email="sharon@gmail.com",
        hashed_password="hash"
    )

    assert user.role == UserRole.STUDENT


def test_booking_defaults_to_pending():
    booking = Booking(
        student_id=1,
        fitness_class_id=1,
        booking_date=date(2030, 1, 1)
    )

    assert booking.status == BookingStatus.PENDING
