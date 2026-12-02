from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

import clock
from models.enums import PlanKind
from services.credits import credits_left, has_credit


class PlanBase(BaseModel):
    """Prices are in kobo (1 naira = 100 kobo): N15,000 is 1500000."""

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    description: str | None = Field(default=None, max_length=500)
    kind: PlanKind
    price_kobo: int = Field(gt=0, le=1_000_000_000)
    classes_included: int | None = Field(default=None, ge=1, le=1000)  # None = unlimited
    duration_days: int = Field(ge=1, le=730)
    is_active: bool = True


class PlanCreate(PlanBase):
    pass


class PlanUpdate(PlanBase):
    pass


class PlanRead(PlanBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class MembershipRead(BaseModel):
    id: int
    user_id: int
    plan_name: str
    credits_total: int | None
    credits_used: int
    credits_left: int | None  # None = unlimited
    start_date: date
    end_date: date
    source: str
    is_active: bool  # valid today and still has classes left

    @classmethod
    def from_membership(cls, membership) -> "MembershipRead":
        today = clock.today()

        return cls(
            id=membership.id,
            user_id=membership.user_id,
            plan_name=membership.plan_name,
            credits_total=membership.credits_total,
            credits_used=membership.credits_used,
            credits_left=credits_left(membership),
            start_date=membership.start_date,
            end_date=membership.end_date,
            source=membership.source,
            is_active=membership.start_date <= today <= membership.end_date and has_credit(membership)
        )


class GrantPlanRequest(BaseModel):
    user_id: int
    plan_id: int


class CheckoutRequest(BaseModel):
    plan_id: int
    callback_url: str | None = Field(default=None, max_length=300)


class CheckoutResponse(BaseModel):
    authorization_url: str
    reference: str


class VerifyRequest(BaseModel):
    reference: str = Field(min_length=5, max_length=100)


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    plan_name: str
    reference: str
    amount_kobo: int
    currency: str
    status: str
    provider: str
    created_at: datetime
    paid_at: datetime | None


class PolicyRead(BaseModel):
    require_membership: bool
    cancel_hours: int
    currency: str
    payments_enabled: bool
