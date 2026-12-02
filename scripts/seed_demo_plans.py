"""Add a few sample plans (skips names that already exist).

    python -m scripts.seed_demo_plans

Prices are in naira here; they are stored in kobo.
"""

from sqlmodel import Session

from database import database
from models.enums import PlanKind
from models.plan_model import Plan
from repositories.plan_repository import PlanRepository

# (name, description, kind, price in naira, classes, valid days)
SAMPLE_PLANS = [
    ("Starter Pack", "4 classes to try us out", PlanKind.PACK, 12_000, 4, 30),
    ("10-Class Pack", "10 classes, use them any time in 60 days", PlanKind.PACK, 28_000, 10, 60),
    ("Monthly 12", "Up to 12 classes a month", PlanKind.MONTHLY, 18_000, 12, 30),
    ("Monthly Unlimited", "Come as often as you like", PlanKind.MONTHLY, 25_000, None, 30),
]


def main() -> None:
    database.create_tables()

    with Session(database.engine) as session:
        repository = PlanRepository(session)
        existing = {plan.name for plan in repository.find_all()}
        added = 0

        for name, description, kind, naira, classes, days in SAMPLE_PLANS:
            if name in existing:
                continue

            repository.save(
                Plan(
                    name=name,
                    description=description,
                    kind=kind.value,
                    price_kobo=naira * 100,
                    classes_included=classes,
                    duration_days=days,
                    is_active=True
                )
            )
            added += 1

    print(f"Added {added} plans ({len(SAMPLE_PLANS) - added} already existed).")


if __name__ == "__main__":
    main()
