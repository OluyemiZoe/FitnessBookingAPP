import sqlite3

from sqlalchemy import inspect

from database import Database


def test_an_old_database_is_upgraded_without_losing_data(tmp_path):
    path = tmp_path / "legacy.db"

    legacy = sqlite3.connect(path)
    legacy.executescript(
        """
        CREATE TABLE user (
            id INTEGER PRIMARY KEY, name VARCHAR NOT NULL,
            email VARCHAR NOT NULL, hashed_password VARCHAR NOT NULL,
            role VARCHAR NOT NULL
        );
        CREATE TABLE fitnessclass (
            id INTEGER PRIMARY KEY, title VARCHAR NOT NULL,
            instructor_id INTEGER, capacity INTEGER NOT NULL
        );
        CREATE TABLE booking (
            id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL,
            fitness_class_id INTEGER NOT NULL, booking_date DATE NOT NULL,
            status VARCHAR NOT NULL
        );
        INSERT INTO user VALUES (1, 'Sharon', 'sharon@gmail.com', 'hash', 'student');
        INSERT INTO fitnessclass VALUES (1, 'Yoga', NULL, 10);
        INSERT INTO booking VALUES (1, 1, 1, '2030-01-01', 'accepted');
        """
    )
    legacy.commit()
    legacy.close()

    database = Database(f"sqlite:///{path}")
    database.create_tables()
    database.create_tables()  # safe to run again

    inspector = inspect(database.engine)
    user_columns = {c["name"] for c in inspector.get_columns("user")}
    class_columns = {c["name"] for c in inspector.get_columns("fitnessclass")}

    assert {"avatar_url", "google_id"} <= user_columns
    assert {"start_time", "end_time", "days_of_week"} <= class_columns
    assert {"membership_id", "credit_used", "reminder_sent_at"} <= {
        c["name"] for c in inspector.get_columns("booking")
    }
    assert {
        "device", "activityrecord", "passwordreset", "plan", "membership",
        "payment", "waitlistentry", "classcancellation"
    } <= set(inspector.get_table_names())

    check = sqlite3.connect(path)

    assert check.execute("SELECT name, avatar_url FROM user").fetchone() == ("Sharon", None)
    assert check.execute("SELECT title, start_time FROM fitnessclass").fetchone() == ("Yoga", None)
    assert check.execute("SELECT status, membership_id FROM booking").fetchone() == ("accepted", None)
