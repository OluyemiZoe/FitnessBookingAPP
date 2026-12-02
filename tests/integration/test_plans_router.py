import hashlib
import hmac
import json

from dependencies import get_booking_policy
from main import app
from models.enums import UserRole
from services.booking_policy import BookingPolicy
from tests.helpers import days_from_now

PLAN = {
    "name": "Monthly 12",
    "kind": "monthly",
    "price_kobo": 1_800_000,
    "classes_included": 12,
    "duration_days": 30
}


def require_plans():
    app.dependency_overrides[get_booking_policy] = lambda: BookingPolicy(
        require_membership=True, cancel_hours=2
    )


def test_the_policy_is_public(client):
    response = client.get("/policy")

    assert response.status_code == 200
    assert response.json() == {
        "require_membership": False,
        "cancel_hours": 0,
        "currency": "NGN",
        "payments_enabled": True
    }


def test_anyone_can_see_active_plans_only(client, make_plan):
    make_plan("Visible")
    make_plan("Hidden", is_active=False)

    response = client.get("/plans")

    assert response.status_code == 200
    assert [p["name"] for p in response.json()] == ["Visible"]


def test_admin_manages_plans(client, auth, make_user):
    admin = make_user(UserRole.ADMIN)

    created = client.post("/plans", json=PLAN, headers=auth(admin))
    plan_id = created.json()["id"]

    updated = client.put(
        f"/plans/{plan_id}",
        json={**PLAN, "name": "Monthly 16", "classes_included": 16, "is_active": False},
        headers=auth(admin)
    )
    everything = client.get("/admin/plans", headers=auth(admin))
    deleted = client.delete(f"/plans/{plan_id}", headers=auth(admin))

    assert created.status_code == 201
    assert updated.json()["name"] == "Monthly 16"
    assert len(everything.json()) == 1
    assert deleted.status_code == 204


def test_students_cannot_manage_plans(client, auth, make_user, make_plan):
    student = make_user()
    plan = make_plan()

    assert client.post("/plans", json=PLAN, headers=auth(student)).status_code == 403
    assert client.put(f"/plans/{plan.id}", json=PLAN, headers=auth(student)).status_code == 403
    assert client.delete(f"/plans/{plan.id}", headers=auth(student)).status_code == 403
    assert client.get("/admin/plans", headers=auth(student)).status_code == 403


def test_a_plan_with_no_price_is_rejected(client, auth, make_user):
    response = client.post(
        "/plans", json={**PLAN, "price_kobo": 0}, headers=auth(make_user(UserRole.ADMIN))
    )

    assert response.status_code == 422


def test_buying_a_plan_with_paystack(client, auth, make_user, make_plan, gateway):
    student = make_user()
    plan = make_plan()

    checkout = client.post("/payments/checkout", json={"plan_id": plan.id}, headers=auth(student))
    reference = checkout.json()["reference"]

    assert checkout.status_code == 200
    assert checkout.json()["authorization_url"].startswith("https://pay.test/")

    # Coming back before paying changes nothing.
    early = client.post("/payments/verify", json={"reference": reference}, headers=auth(student))

    assert early.status_code == 400

    gateway.pay(reference, plan.price_kobo)

    verified = client.post("/payments/verify", json={"reference": reference}, headers=auth(student))
    mine = client.get("/memberships/me", headers=auth(student))
    payments = client.get("/payments/me", headers=auth(student))

    assert verified.status_code == 200
    assert verified.json()["is_active"] is True
    assert verified.json()["credits_left"] == 12
    assert len(mine.json()) == 1
    assert payments.json()[0]["status"] == "success"


def test_paying_needs_a_login(client, make_plan):
    assert client.post("/payments/checkout", json={"plan_id": make_plan().id}).status_code == 401


def test_the_webhook_activates_a_plan(client, auth, make_user, make_plan):
    student = make_user()
    plan = make_plan()
    reference = client.post(
        "/payments/checkout", json={"plan_id": plan.id}, headers=auth(student)
    ).json()["reference"]

    body = json.dumps({
        "event": "charge.success",
        "data": {"reference": reference, "status": "success", "amount": plan.price_kobo, "currency": "NGN"}
    }).encode()
    signature = hmac.new(b"sk_test_secret", body, hashlib.sha512).hexdigest()

    response = client.post(
        "/payments/webhook",
        content=body,
        headers={"x-paystack-signature": signature, "content-type": "application/json"}
    )

    assert response.status_code == 200
    assert len(client.get("/memberships/me", headers=auth(student)).json()) == 1


def test_the_webhook_refuses_a_bad_signature(client):
    response = client.post(
        "/payments/webhook",
        content=b'{"event":"charge.success"}',
        headers={"x-paystack-signature": "nope", "content-type": "application/json"}
    )

    assert response.status_code == 401


def test_admin_can_activate_a_plan_paid_in_cash(client, auth, make_user, make_plan):
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    plan = make_plan(classes_included=4)

    granted = client.post(
        "/admin/memberships",
        json={"user_id": student.id, "plan_id": plan.id},
        headers=auth(admin)
    )
    listing = client.get(f"/admin/memberships?user_id={student.id}", headers=auth(admin))
    payments = client.get("/admin/payments", headers=auth(admin))

    assert granted.status_code == 201
    assert granted.json()["source"] == "manual"
    assert granted.json()["credits_left"] == 4
    assert len(listing.json()) == 1
    assert payments.json()[0]["provider"] == "manual"


def test_students_cannot_grant_plans(client, auth, make_user, make_plan):
    student = make_user()

    response = client.post(
        "/admin/memberships",
        json={"user_id": student.id, "plan_id": make_plan().id},
        headers=auth(student)
    )

    assert response.status_code == 403


def test_booking_needs_a_plan_when_plans_are_required(
    client, auth, make_user, make_class, make_plan
):
    require_plans()
    admin = make_user(UserRole.ADMIN)
    student = make_user()
    fitness_class = make_class()
    payload = {"fitness_class_id": fitness_class.id, "booking_date": days_from_now(2).isoformat()}

    refused = client.post("/bookings", json=payload, headers=auth(student))

    client.post(
        "/admin/memberships",
        json={"user_id": student.id, "plan_id": make_plan(classes_included=3).id},
        headers=auth(admin)
    )

    accepted = client.post("/bookings", json=payload, headers=auth(student))

    assert refused.status_code == 402
    assert accepted.status_code == 201
    assert accepted.json()["status"] == "accepted"
    assert client.get("/memberships/me", headers=auth(student)).json()[0]["credits_left"] == 2
