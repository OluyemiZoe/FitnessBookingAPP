"""Copy the data of an old fitness.db into a fresh database.

The first version of the app stored plain-text passwords and had a looser
schema. This script reads such a database (read-only), and writes a NEW
database with the current schema:

    python -m scripts.migrate_legacy_db legacy/fitness.db --target fitness.db

* plain-text passwords are hashed (existing argon2 hashes are kept as they are)
* emails are lower-cased, duplicates are skipped
* classes whose instructor is not an instructor become unassigned
* rows that cannot be valid under the new rules are skipped and reported

Nothing is ever written to the source file, and an existing target file is
never overwritten.
"""

import argparse
import sqlite3
import sys
from datetime import date
from pathlib import Path

from sqlmodel import Session

from database import Database
from models.booking_model import Booking
from models.class_model import FitnessClass
from models.enums import BookingStatus, UserRole
from models.user_model import User
from security import hash_password
from services.user_service import normalize_email

VALID_ROLES = {role.value for role in UserRole}
VALID_STATUSES = {status.value for status in BookingStatus}


def read_rows(connection: sqlite3.Connection, table: str) -> list[dict]:
    try:
        cursor = connection.execute(f"SELECT * FROM {table}")
    except sqlite3.OperationalError:
        return []

    return [dict(row) for row in cursor.fetchall()]


def migrate(source: Path, target: Path) -> int:
    if not source.exists():
        print(f"Source database not found: {source}", file=sys.stderr)
        return 1

    if target.exists():
        print(
            f"Target {target} already exists. Move it away first; "
            "this script never overwrites a database.",
            file=sys.stderr
        )
        return 1

    connection = sqlite3.connect(f"{source.resolve().as_uri()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row

    legacy_users = read_rows(connection, "user")
    legacy_classes = read_rows(connection, "fitnessclass")
    legacy_bookings = read_rows(connection, "booking")
    connection.close()

    database = Database(f"sqlite:///{target.resolve().as_posix()}")
    database.create_tables()

    skipped: list[str] = []
    weak_passwords: list[str] = []

    with Session(database.engine) as session:
        # ---- users ----
        users: dict[int, User] = {}
        emails: set[str] = set()

        for row in legacy_users:
            email = normalize_email(row["email"] or "")
            name = (row["name"] or "").strip()

            if not email or not name:
                skipped.append(f"user {row['id']}: missing name or email")
                continue

            if email in emails:
                skipped.append(f"user {row['id']}: duplicate email {email}")
                continue

            stored = row["password"] or ""

            if stored.startswith("$argon2"):
                hashed = stored
            else:
                hashed = hash_password(stored)
                weak_passwords.append(email)

            role = row["role"] if row["role"] in VALID_ROLES else "student"

            user = User(
                id=row["id"],
                name=name,
                email=email,
                hashed_password=hashed,
                role=role
            )

            session.add(user)
            users[row["id"]] = user
            emails.add(email)

        session.flush()

        # ---- classes ----
        classes: dict[int, FitnessClass] = {}

        for row in legacy_classes:
            title = (row["title"] or "").strip()
            capacity = row["capacity"]

            if not title or capacity is None or capacity <= 0:
                skipped.append(f"class {row['id']}: invalid title or capacity")
                continue

            instructor_id = row.get("instructor_id")
            instructor = users.get(instructor_id)

            if instructor is None or instructor.role != UserRole.INSTRUCTOR:
                instructor_id = None

            fitness_class = FitnessClass(
                id=row["id"],
                title=title,
                instructor_id=instructor_id,
                capacity=capacity
            )

            session.add(fitness_class)
            classes[row["id"]] = fitness_class

        session.flush()

        # ---- bookings ----
        for row in legacy_bookings:
            student = users.get(row["student_id"])

            if student is None or row["fitness_class_id"] not in classes:
                skipped.append(f"booking {row['id']}: unknown student or class")
                continue

            try:
                booking_date = date.fromisoformat(str(row["booking_date"]))
            except ValueError:
                skipped.append(f"booking {row['id']}: invalid date")
                continue

            status = row.get("status")

            session.add(
                Booking(
                    id=row["id"],
                    student_id=row["student_id"],
                    fitness_class_id=row["fitness_class_id"],
                    booking_date=booking_date,
                    status=status if status in VALID_STATUSES else "pending"
                )
            )

        session.commit()

    print(
        f"Migrated {len(users)} users, {len(classes)} classes "
        f"into {target}"
    )

    if weak_passwords:
        print(
            "\nThese accounts had plain-text passwords which are now hashed. "
            "Ask the owners to change them (new passwords need 8+ chars):"
        )
        for email in weak_passwords:
            print(f"  - {email}")

    if skipped:
        print("\nSkipped rows:")
        for message in skipped:
            print(f"  - {message}")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("source", type=Path, help="the old database file")
    parser.add_argument(
        "--target",
        type=Path,
        default=Path("fitness.db"),
        help="the new database file to create (default: fitness.db)"
    )
    args = parser.parse_args()

    return migrate(args.source, args.target)


if __name__ == "__main__":
    sys.exit(main())
