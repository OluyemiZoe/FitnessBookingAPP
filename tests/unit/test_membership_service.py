from datetime import date, datetime, time, timedelta

import pytest

from exceptions import (
    BadRequestError,
    NotFoundError,
    PermissionDeniedError
)
from models.enums import UserRole

TODAY = date.today()


@pytest.fixture(autouse=True)
def frozen_clock(set_now):
    set_now(datetime.combine(TODAY, time(10, 0)))


@pytest.fixture
def admin(make_user):
    return make_user(UserRole.ADMIN)


# ------------------------------------------------------------------ plans

def test_only_an_admin_manages_plans(membership_service, make_user):
    with pytest.raises(PermissionDeniedError):
        membership_service.create_plan(make_user(), "X", "monthly", 100_000, 30)


def test_admin_creates_updates_and_deletes_a_plan(membership_service, admin):
    plan = membership_service.create_plan(
        admin, "  Monthly 12 ", "monthly", 1_800_000, 30, classes_included=12
    )

    assert plan.name == "Monthly 12"
    assert plan.classes_included == 12

    updated = membership_service.update_plan(
        admin, plan.id, "Monthly 16", "monthly", 2_000_000, 30, 16, "More!", True
    )

    assert updated.name == "Monthly 16"
    assert updated.description == "More!"

    membership_service.delete_plan(admin, plan.id)

    assert membership_service.list_plans() == []


def test_inactive_plans_are_hidden_from_members(membership_service, admin, make_plan):
    make_plan("Visible")
    make_plan("Hidden", is_active=False)

    assert [p.name for p in membership_service.list_plans()] == ["Visible"] or len(
        membership_service.list_plans()
    ) == 1
    assert len(membership_service.list_all_plans(admin)) == 2


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": "  "},
        {"kind": "weekly"},
        {"price_kobo": 0},
        {"duration_days": 0},
        {"classes_included": 0},
        {"kind": "pack", "classes_included": None},
    ]
)
def test_invalid_plans_are_rejected(membership_service, admin, overrides):
    values = dict(name="Plan", kind="monthly", price_kobo=100_000, duration_days=30, classes_included=5)
    values.update(overrides)

    with pytest.raises(BadRequestError):
        membership_service.create_plan(
            admin, values["name"], values["kind"], values["price_kobo"],
            values["duration_days"], values["classes_included"]
        )


# -------------------------------------------------------------- checkout

def test_checkout_creates_a_pending_payment_and_a_pay_url(
    membership_service, payment_repository, gateway, make_user, make_plan
):
    student = make_user()
    plan = make_plan(price_kobo=1_800_000)

    result = membership_service.start_checkout(student, plan.id)

    payment = payment_repository.find_by_reference(result["reference"])

    assert result["authorization_url"] == f"https://pay.test/{result['reference']}"
    assert payment.status == "pending"
    assert payment.amount_kobo == 1_800_000
    assert gateway.initialized[0]["email"] == student.email


def test_checkout_needs_payments_to_be_set_up(membership_service, gateway, make_user, make_plan):
    gateway.secret_key = None

    with pytest.raises(BadRequestError):
        membership_service.start_checkout(make_user(), make_plan().id)


def test_a_switched_off_plan_cannot_be_bought(membership_service, make_user, make_plan):
    with pytest.raises(NotFoundError):
        membership_service.start_checkout(make_user(), make_plan(is_active=False).id)


# ---------------------------------------------------------- confirmation

def pay(membership_service, gateway, student, plan, amount=None):
    reference = membership_service.start_checkout(student, plan.id)["reference"]
    gateway.pay(reference, amount if amount is not None else plan.price_kobo)

    return reference


def test_a_paid_plan_is_activated(
    membership_service, payment_repository, gateway, notifier, make_user, make_plan
):
    student = make_user()
    plan = make_plan(classes_included=12, duration_days=30)
    reference = pay(membership_service, gateway, student, plan)

    membership = membership_service.confirm_payment(student, reference)

    assert membership.credits_total == 12
    assert membership.credits_used == 0
    assert membership.start_date == TODAY
    assert membership.end_date == TODAY + timedelta(days=29)
    assert membership.source == "paystack"
    assert payment_repository.find_by_reference(reference).status == "success"
    assert "Receipt: Monthly 12" in notifier.subjects(student.email)


def test_an_unlimited_plan_has_no_credit_limit(membership_service, gateway, make_user, make_plan):
    student = make_user()
    reference = pay(membership_service, gateway, student, make_plan(classes_included=None))

    assert membership_service.confirm_payment(student, reference).credits_total is None


def test_confirming_twice_activates_only_once(
    membership_service, gateway, make_user, make_plan
):
    student = make_user()
    reference = pay(membership_service, gateway, student, make_plan())

    first = membership_service.confirm_payment(student, reference)
    second = membership_service.confirm_payment(student, reference)

    assert first.id == second.id
    assert len(membership_service.my_memberships(student)) == 1


def test_paying_less_than_the_price_activates_nothing(
    membership_service, payment_repository, gateway, make_user, make_plan
):
    student = make_user()
    reference = pay(membership_service, gateway, student, make_plan(), amount=100)

    with pytest.raises(BadRequestError):
        membership_service.confirm_payment(student, reference)

    assert payment_repository.find_by_reference(reference).status == "failed"
    assert membership_service.my_memberships(student) == []


def test_an_unfinished_payment_stays_pending(
    membership_service, payment_repository, make_user, make_plan
):
    student = make_user()
    reference = membership_service.start_checkout(student, make_plan().id)["reference"]

    with pytest.raises(BadRequestError):
        membership_service.confirm_payment(student, reference)

    assert payment_repository.find_by_reference(reference).status == "pending"


def test_a_failed_payment_is_recorded(
    membership_service, payment_repository, gateway, make_user, make_plan
):
    student = make_user()
    reference = membership_service.start_checkout(student, make_plan().id)["reference"]
    gateway.pay(reference, 0, status="failed")

    with pytest.raises(BadRequestError):
        membership_service.confirm_payment(student, reference)

    assert payment_repository.find_by_reference(reference).status == "failed"


def test_someone_else_cannot_confirm_my_payment(
    membership_service, gateway, make_user, make_plan
):
    student, other = make_user(), make_user()
    reference = pay(membership_service, gateway, student, make_plan())

    with pytest.raises(NotFoundError):
        membership_service.confirm_payment(other, reference)

    with pytest.raises(NotFoundError):
        membership_service.confirm_payment(student, "fb_pay_unknown")


# --------------------------------------------------------------- webhook

def event(reference, amount, status="success", name="charge.success"):
    return {
        "event": name,
        "data": {"reference": reference, "status": status, "amount": amount, "currency": "NGN"}
    }


def test_the_webhook_activates_a_plan_even_if_the_tab_was_closed(
    membership_service, make_user, make_plan
):
    student = make_user()
    plan = make_plan()
    reference = membership_service.start_checkout(student, plan.id)["reference"]

    membership_service.handle_webhook(event(reference, plan.price_kobo))
    membership_service.handle_webhook(event(reference, plan.price_kobo))

    assert len(membership_service.my_memberships(student)) == 1


def test_the_webhook_ignores_wrong_amounts_unknown_payments_and_other_events(
    membership_service, make_user, make_plan
):
    student = make_user()
    plan = make_plan()
    reference = membership_service.start_checkout(student, plan.id)["reference"]

    membership_service.handle_webhook(event(reference, 5))
    membership_service.handle_webhook(event("unknown", plan.price_kobo))
    membership_service.handle_webhook(event(reference, plan.price_kobo, name="transfer.success"))

    assert membership_service.my_memberships(student) == []


# --------------------------------------------------------- paid at the gym

def test_an_admin_can_activate_a_plan_paid_in_cash(
    membership_service, payment_repository, admin, make_user, make_plan
):
    student = make_user()
    plan = make_plan(classes_included=4)

    membership = membership_service.grant_plan(admin, student.id, plan.id)

    assert membership.source == "manual"
    assert membership.credits_total == 4

    (payment,) = membership_service.my_payments(student)

    assert payment.provider == "manual"
    assert payment.status == "success"
    assert payment.amount_kobo == plan.price_kobo


def test_granting_rules(membership_service, admin, make_user, make_plan):
    student = make_user()
    plan = make_plan()

    with pytest.raises(PermissionDeniedError):
        membership_service.grant_plan(student, student.id, plan.id)

    with pytest.raises(NotFoundError):
        membership_service.grant_plan(admin, 9999, plan.id)

    with pytest.raises(NotFoundError):
        membership_service.grant_plan(admin, student.id, 9999)


def test_admin_can_review_memberships_and_payments(membership_service, admin, make_user, make_plan):
    student = make_user()
    membership_service.grant_plan(admin, student.id, make_plan().id)

    assert len(membership_service.user_memberships(admin, student.id)) == 1
    assert len(membership_service.recent_payments(admin)) == 1

    with pytest.raises(PermissionDeniedError):
        membership_service.recent_payments(student)
