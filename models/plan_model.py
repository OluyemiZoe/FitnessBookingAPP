from sqlmodel import Field, SQLModel

from models.enums import PlanKind


class Plan(SQLModel, table=True):
    """Something a member can buy: a monthly plan or a pack of classes."""

    id: int | None = Field(default=None, primary_key=True)

    name: str

    description: str | None = Field(default=None)

    kind: str = Field(default=PlanKind.MONTHLY.value)

    # Money is kept in the smallest unit (kobo for NGN) so there are no
    # rounding errors: 15,000 naira is 1_500_000.
    price_kobo: int

    # How many classes it includes. None means unlimited.
    classes_included: int | None = Field(default=None)

    # How many days it stays valid after purchase.
    duration_days: int

    is_active: bool = Field(default=True)
