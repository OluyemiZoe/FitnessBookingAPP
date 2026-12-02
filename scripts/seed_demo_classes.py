"""Add a sample timetable of classes (skips titles that already exist).

    python -m scripts.seed_demo_classes

Handy for development. In real use, admins manage classes from the
"Manage classes" page.
"""

from datetime import time

from sqlmodel import Session

from database import database
from models.class_model import FitnessClass
from repositories.class_repository import ClassRepository

# (title, capacity, start, end)
SAMPLE_CLASSES = [
    ("Morning Yoga", 10, time(6, 30), time(7, 30)),
    ("Evening Yoga", 12, time(18, 30), time(19, 30)),
    ("HIIT Bootcamp", 15, time(7, 0), time(8, 0)),
    ("Pilates", 12, time(9, 0), time(10, 0)),
    ("Spin Cycle", 20, time(17, 30), time(18, 30)),
    ("Zumba Dance", 25, time(19, 0), time(20, 0)),
    ("Strength & Conditioning", 12, time(16, 0), time(17, 0)),
    ("Boxing Fundamentals", 16, time(20, 0), time(21, 0)),
]


def main() -> None:
    database.create_tables()

    with Session(database.engine) as session:
        repository = ClassRepository(session)
        existing = {c.title: c for c in repository.find_all()}

        added = updated = 0

        for title, capacity, start, end in SAMPLE_CLASSES:
            fitness_class = existing.get(title)

            if fitness_class is None:
                repository.save(
                    FitnessClass(
                        title=title,
                        capacity=capacity,
                        start_time=start,
                        end_time=end
                    )
                )
                added += 1
            elif fitness_class.start_time is None:
                # An earlier run created it without times: fill them in.
                fitness_class.start_time = start
                fitness_class.end_time = end
                repository.save(fitness_class)
                updated += 1

    print(f"Added {added} classes, gave times to {updated} existing ones.")


if __name__ == "__main__":
    main()
