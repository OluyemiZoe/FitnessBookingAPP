import json
from typing import Annotated

from fastapi import APIRouter, Header, Request, status
from starlette.concurrency import run_in_threadpool

from dependencies import (
    BookingPolicyDep,
    CurrentUser,
    MembershipServiceDep,
    PaymentGatewayDep
)
from config import settings
from exceptions import AuthenticationError
from schemas.plan_schema import (
    CheckoutRequest,
    CheckoutResponse,
    GrantPlanRequest,
    MembershipRead,
    PaymentRead,
    PlanCreate,
    PlanRead,
    PlanUpdate,
    PolicyRead,
    VerifyRequest
)

router = APIRouter(tags=["Plans & payments"])


@router.get("/policy", response_model=PolicyRead)
def get_policy(gateway: PaymentGatewayDep, policy: BookingPolicyDep):
    """The gym's booking rules, for the website to show to members."""

    return PolicyRead(
        require_membership=policy.require_membership,
        cancel_hours=policy.cancel_hours,
        currency=settings.currency,
        payments_enabled=gateway.configured
    )


# ------------------------------------------------------------------ plans

@router.get("/plans", response_model=list[PlanRead])
def list_plans(membership_service: MembershipServiceDep):
    """The plans members can buy."""

    return membership_service.list_plans()


@router.get("/admin/plans", response_model=list[PlanRead])
def list_all_plans(current_user: CurrentUser, membership_service: MembershipServiceDep):
    """Admin only: includes plans that are switched off."""

    return membership_service.list_all_plans(current_user)


@router.post("/plans", response_model=PlanRead, status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: PlanCreate,
    current_user: CurrentUser,
    membership_service: MembershipServiceDep
):
    """Admin only. Prices are in kobo (N15,000 = 1500000)."""

    return membership_service.create_plan(
        current_user,
        payload.name,
        payload.kind,
        payload.price_kobo,
        payload.duration_days,
        payload.classes_included,
        payload.description,
        payload.is_active
    )


@router.put("/plans/{plan_id}", response_model=PlanRead)
def update_plan(
    plan_id: int,
    payload: PlanUpdate,
    current_user: CurrentUser,
    membership_service: MembershipServiceDep
):
    """Admin only."""

    return membership_service.update_plan(
        current_user,
        plan_id,
        payload.name,
        payload.kind,
        payload.price_kobo,
        payload.duration_days,
        payload.classes_included,
        payload.description,
        payload.is_active
    )


@router.delete("/plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plan(
    plan_id: int,
    current_user: CurrentUser,
    membership_service: MembershipServiceDep
):
    """Admin only. Plans already bought are not affected."""

    membership_service.delete_plan(current_user, plan_id)


# ---------------------------------------------------------- what I own

@router.get("/memberships/me", response_model=list[MembershipRead])
def my_memberships(current_user: CurrentUser, membership_service: MembershipServiceDep):
    return [
        MembershipRead.from_membership(m)
        for m in membership_service.my_memberships(current_user)
    ]


@router.get("/payments/me", response_model=list[PaymentRead])
def my_payments(current_user: CurrentUser, membership_service: MembershipServiceDep):
    return membership_service.my_payments(current_user)


# ---------------------------------------------------------------- paying

@router.post("/payments/checkout", response_model=CheckoutResponse)
def checkout(
    payload: CheckoutRequest,
    current_user: CurrentUser,
    membership_service: MembershipServiceDep
):
    """Start paying for a plan. Send the person to ``authorization_url``."""

    return membership_service.start_checkout(
        current_user,
        payload.plan_id,
        payload.callback_url
    )


@router.post("/payments/verify", response_model=MembershipRead)
def verify_payment(
    payload: VerifyRequest,
    current_user: CurrentUser,
    membership_service: MembershipServiceDep
):
    """Called when the person returns from Paystack. Activates the plan once
    Paystack confirms the payment."""

    return MembershipRead.from_membership(
        membership_service.confirm_payment(current_user, payload.reference)
    )


@router.post("/payments/webhook", include_in_schema=False)
async def paystack_webhook(
    request: Request,
    gateway: PaymentGatewayDep,
    membership_service: MembershipServiceDep,
    x_paystack_signature: Annotated[str | None, Header()] = None
):
    """Paystack calls this itself after a payment, so a plan is still
    activated if the person closes the tab. Set it as the webhook URL in the
    Paystack dashboard."""

    raw_body = await request.body()

    if not gateway.valid_signature(raw_body, x_paystack_signature):
        raise AuthenticationError("Invalid signature")

    await run_in_threadpool(membership_service.handle_webhook, json.loads(raw_body))

    return {"status": "ok"}


# ------------------------------------------------- paid at the gym (admin)

@router.post(
    "/admin/memberships",
    response_model=MembershipRead,
    status_code=status.HTTP_201_CREATED
)
def grant_plan(
    payload: GrantPlanRequest,
    current_user: CurrentUser,
    membership_service: MembershipServiceDep
):
    """Admin only: activate a plan for someone who paid in cash or by transfer."""

    return MembershipRead.from_membership(
        membership_service.grant_plan(current_user, payload.user_id, payload.plan_id)
    )


@router.get("/admin/memberships", response_model=list[MembershipRead])
def list_user_memberships(
    user_id: int,
    current_user: CurrentUser,
    membership_service: MembershipServiceDep
):
    return [
        MembershipRead.from_membership(m)
        for m in membership_service.user_memberships(current_user, user_id)
    ]


@router.get("/admin/payments", response_model=list[PaymentRead])
def recent_payments(current_user: CurrentUser, membership_service: MembershipServiceDep):
    return membership_service.recent_payments(current_user)
