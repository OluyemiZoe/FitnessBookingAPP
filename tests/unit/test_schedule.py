from datetime import date, datetime, time, timedelta

from models.class_model import FitnessClass
from services.schedule import has_ended, next_session_date, session_end

TODAY = date.today()


def evening_class():
    return FitnessClass(title="Evening", capacity=5, start_time=time(18, 0), end_time=time(19, 0))


def test_session_end_combines_date_and_end_time():
    assert session_end(evening_class(), TODAY) == datetime.combine(TODAY, time(19, 0))


def test_a_class_without_end_time_runs_all_day():
    fitness_class = FitnessClass(title="All day", capacity=5)

    assert session_end(fitness_class, TODAY).time() == time(23, 59, 59)


def test_has_ended(set_now):
    set_now(datetime.combine(TODAY, time(18, 30)))

    assert not has_ended(evening_class(), TODAY)

    set_now(datetime.combine(TODAY, time(19, 0)))

    assert has_ended(evening_class(), TODAY)
    assert not has_ended(evening_class(), TODAY + timedelta(days=1))


def test_next_session_is_today_until_it_ends_then_tomorrow(set_now):
    set_now(datetime.combine(TODAY, time(10, 0)))
    assert next_session_date(evening_class()) == TODAY

    set_now(datetime.combine(TODAY, time(20, 0)))
    assert next_session_date(evening_class()) == TODAY + timedelta(days=1)
