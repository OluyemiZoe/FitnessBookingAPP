import secrets
import threading
from datetime import timedelta

import clock
from exceptions import (
    AppError,
    BadRequestError,
    NotFoundError
)
from models.enums import PaymentStatus, PlanKind
from models.membership_model import Membership
from models.payment_model import Payment
from models.plan_model import Plan
from models.user_model import User
from services.notifier import Notifier
from services.permissions import ensure_admin, is_admin

# Verify-page and webhook can arrive together: only one may create the plan.
_FULFIL_LOCK = threading.Lock()


class MembershipService:
    """Plans, buying them (Paystack or paid at the gym), and what members own."""

    def __init__(
        self,
        plan_repository,
        membership_repository,
        payment_repository,
        user_repository,
        gateway,
        notifier=None,
        frontend_url: str = "http://localhost:5173",
        currency: str = "NGN"
    ):
        self.plan_repository = plan_repository
        self.membership_repository = membership_repository
        self.payment_repository = payment_repository
        self.user_repository = user_repository
        self.gateway = gateway
        self.notifier = notifier or Notifier()
        self.frontend_url = frontend_url
        self.currency = currency

    # -------------------------------------------------------------- plans

    def list_plans(self, include_inactive: bool = False) -> list[Plan]:
        return self.plan_repository.find_all(active_only=not include_inactive)

    def list_all_plans(self, actor: User) -> list[Plan]:
        """Admin view: includes plans that are switched off."""

        ensure_admin(actor)

        return self.plan_repository.find_all(active_only=False)

    def create_plan(
        self,
        actor: User,
        name: str,
        kind: PlanKind | str,
        price_kobo: int,
        duration_days: int,
        classes_included: int | None = None,
        description: str | None = None,
        is_active: bool = True
    ) -> Plan:
        ensure_admin(actor)

        plan = Plan(is_active=is_active)
        self._apply(plan, name, kind, price_kobo, duration_days, classes_included, description)

        return self.plan_repository.save(plan)

    def update_plan(
        self,
        actor: User,
        plan_id: int,
        name: str,
        kind: PlanKind | str,
        price_kobo: int,
        duration_days: int,
        classes_included: int | None = None,
        description: str | None = None,
        is_active: bool = True
    ) -> Plan:
        ensure_admin(actor)

        plan = self._get_plan(plan_id)
        self._apply(plan, name, kind, price_kobo, duration_days, classes_included, description)
        plan.is_active = is_active

        return self.plan_repository.save(plan)

    def delete_plan(self, actor: User, plan_id: int) -> None:
        """Memberships and payments already made keep their own copy of the
        plan's details, so deleting a plan never changes them."""

        ensure_admin(actor)
        self._get_plan(plan_id)
        self.plan_repository.delete(plan_id)

    def _apply(self, plan, name, kind, price_kobo, duration_days, classes_included, description):
        name = (name or "").strip()

        if not name:
            raise BadRequestError("Give the plan a name")

        try:
            kind = PlanKind(kind)
        except ValueError as error:
            raise BadRequestError("Plan kind must be monthly or pack") from error

        if price_kobo is None or price_kobo <= 0:
            raise BadRequestError("The price must be greater than zero")

        if duration_days is None or not 1 <= duration_days <= 730:
            raise BadRequestError("Duration must be between 1 and 730 days")

        if classes_included is not None and classes_included < 1:
            raise BadRequestError("A plan must include at least one class (or be unlimited)")

        if kind == PlanKind.PACK and classes_included is None:
            raise BadRequestError("A class pack needs a number of classes")

        plan.name = name
        plan.kind = kind.value
        plan.price_kobo = price_kobo
        plan.duration_days = duration_days
        plan.classes_included = classes_included
        plan.description = (description or "").strip() or None

    # ----------------------------------------------------------- checkout

    def start_checkout(self, actor: User, plan_id: int, callback_url: str | None = None) -> dict:
        """Create a pending payment and the Paystack page to pay on."""

        plan = self._get_plan(plan_id)

        if not plan.is_active:
            raise NotFoundError("Plan not found")

        if not self.gateway.configured:
            raise BadRequestError(
                "Online payments are not set up yet. Ask the gym to activate your plan."
            )

        payment = self.payment_repository.save(
            self._new_payment(actor.id, plan, f"fb_pay_{secrets.token_hex(10)}", "paystack")
        )

        try:
            url = self.gateway.initialize(
                actor.email,
                plan.price_kobo,
                payment.reference,
                callback_url or f"{self.frontend_url}/payment/callback",
                self.currency,
                {"plan_id": plan.id, "user_id": actor.id}
            )
        except AppError:
            payment.status = PaymentStatus.FAILED.value
            self.payment_repository.save(payment)

            raise

        return {"authorization_url": url, "reference": payment.reference}

    def confirm_payment(self, actor: User, reference: str) -> Membership:
        """Called when the person comes back from Paystack. We ask Paystack
        what happened; the browser's word is never trusted."""

        payment = self.payment_repository.find_by_reference(reference)

        if payment is None or (payment.user_id != actor.id and not is_admin(actor)):
            raise NotFoundError("Payment not found")

        if payment.status == PaymentStatus.SUCCESS and payment.membership_id:
            return self.membership_repository.find_by_id(payment.membership_id)

        result = self.gateway.verify(reference)

        return self._settle(payment, result["status"], result["amount"], result["currency"])

    def handle_webhook(self, event: dict) -> None:
        """Paystack tells us about a payment even if the person closed the tab."""

        if event.get("event") != "charge.success":
            return

        data = event.get("data") or {}
        payment = self.payment_repository.find_by_reference(data.get("reference", ""))

        if payment is None:
            return

        try:
            self._settle(payment, data.get("status"), data.get("amount"), data.get("currency"))
        except BadRequestError:
            pass  # not a usable payment: nothing to do

    def _settle(self, payment: Payment, status, amount, currency) -> Membership:
        if status == "success":
            if amount != payment.amount_kobo or currency != payment.currency:
                payment.status = PaymentStatus.FAILED.value
                self.payment_repository.save(payment)

                raise BadRequestError("The amount paid did not match the plan price")

            return self._fulfil(payment)

        if status in ("failed", "reversed"):
            payment.status = PaymentStatus.FAILED.value
            self.payment_repository.save(payment)

            raise BadRequestError("The payment failed. You have not been charged for a plan.")

        raise BadRequestError("The payment has not been completed yet")

    def _fulfil(self, payment: Payment) -> Membership:
        """Turn a paid payment into a membership, exactly once."""

        with _FULFIL_LOCK:
            fresh = self.payment_repository.find_by_reference(payment.reference)

            if fresh.status == PaymentStatus.SUCCESS and fresh.membership_id:
                return self.membership_repository.find_by_id(fresh.membership_id)

            today = clock.today()

            membership = self.membership_repository.save(
                Membership(
                    user_id=fresh.user_id,
                    plan_id=fresh.plan_id,
                    plan_name=fresh.plan_name,
                    credits_total=fresh.plan_credits,
                    credits_used=0,
                    start_date=today,
                    end_date=today + timedelta(days=fresh.plan_duration_days - 1),
                    source=fresh.provider,
                    created_at=clock.now()
                ),
                commit=False
            )

            fresh.status = PaymentStatus.SUCCESS.value
            fresh.paid_at = clock.now()
            fresh.membership_id = membership.id

            self.payment_repository.save(fresh)

        user = self.user_repository.find_by_id(fresh.user_id)

        if user is not None:
            self.notifier.payment_receipt(
                user, fresh.plan_name, fresh.amount_kobo, membership.end_date, fresh.currency
            )

        return membership

    # ---------------------------------------------------- paid at the gym

    def grant_plan(self, actor: User, user_id: int, plan_id: int) -> Membership:
        """An admin activates a plan for someone who paid in cash, by bank
        transfer or on a POS machine."""

        ensure_admin(actor)

        user = self.user_repository.find_by_id(user_id)

        if user is None:
            raise NotFoundError("User not found")

        plan = self._get_plan(plan_id)

        payment = self.payment_repository.save(
            self._new_payment(user.id, plan, f"manual_{secrets.token_hex(10)}", "manual")
        )

        return self._fulfil(payment)

    # ------------------------------------------------------------- reading

    def my_memberships(self, actor: User) -> list[Membership]:
        return self.membership_repository.find_by_user(actor.id)

    def my_payments(self, actor: User) -> list[Payment]:
        return self.payment_repository.find_by_user(actor.id)

    def user_memberships(self, actor: User, user_id: int) -> list[Membership]:
        ensure_admin(actor)

        return self.membership_repository.find_by_user(user_id)

    def recent_payments(self, actor: User, limit: int = 100) -> list[Payment]:
        ensure_admin(actor)

        return self.payment_repository.find_recent(limit)

    # ------------------------------------------------------------- helpers

    def _get_plan(self, plan_id: int) -> Plan:
        plan = self.plan_repository.find_by_id(plan_id)

        if plan is None:
            raise NotFoundError("Plan not found")

        return plan

    def _new_payment(self, user_id: int, plan: Plan, reference: str, provider: str) -> Payment:
        return Payment(
            user_id=user_id,
            plan_id=plan.id,
            plan_name=plan.name,
            plan_credits=plan.classes_included,
            plan_duration_days=plan.duration_days,
            reference=reference,
            amount_kobo=plan.price_kobo,
            currency=self.currency,
            status=PaymentStatus.PENDING.value,
            provider=provider,
            created_at=clock.now()
        )
