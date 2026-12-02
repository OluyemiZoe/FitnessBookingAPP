from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import inspect

from database import Database
from models.booking_model import Booking


def test_to_create_database():
    database = Database("sqlite://")

    assert database.engine is not None


def test_tables_are_created():
    database = Database("sqlite://")
    database.create_tables()

    tables = inspect(database.engine).get_table_names()

    assert "user" in tables
    assert "fitnessclass" in tables
    assert "booking" in tables


def test_foreign_keys_are_enforced(booking_repository):
    booking = Booking(
        student_id=999,
        fitness_class_id=999,
        booking_date=date.today()
    )

    with pytest.raises(IntegrityError):
        booking_repository.save(booking)
