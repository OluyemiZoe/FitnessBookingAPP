# Fitness Booking API

Backend for booking fitness classes. Built with FastAPI + SQLModel, organised in layers:

```
routers/       HTTP endpoints (thin: parse the request, call a service)
services/      business rules and permissions
repositories/  database queries
models/        database tables
schemas/       request / response shapes (validation)
```

## Setup

Requires Python 3.13+.

```bash
# with uv
uv sync

# or with pip
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env`, set `SECRET_KEY`, then run:

```bash
uvicorn main:app --reload --env-file .env
```

Interactive docs: http://127.0.0.1:8000/docs (use the **Authorize** button after logging in).

### First admin

Either set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env` (created at start-up if no admin exists), or run:

```bash
python -m scripts.create_admin --name "Jane Admin" --email jane@yourgym.com
```

### Tests

```bash
pytest
```

### Importing the old database

The previous version stored plain-text passwords and used a different schema, so its `fitness.db` cannot be used directly. Copy its data into a new database (hashing passwords on the way):

```bash
python -m scripts.migrate_legacy_db legacy/fitness.db --target fitness.db
```

## Roles

| Action | Public | Student | Instructor | Admin |
|---|:-:|:-:|:-:|:-:|
| Register, log in, browse classes / availability / instructors | yes | yes | yes | yes |
| Book a class | | yes (self) | | yes (for a student) |
| View / reschedule / cancel a booking | | own | view own classes' | all |
| Accept, decline, delete a booking | | | | yes |
| Create, update, delete classes, assign instructors | | | | yes |
| Manage users and roles | | own profile | own profile | yes |

Public registration always creates a **student**. Only an admin can create instructors and admins.

## Booking rules

* A booking is for one class on one **date**. Capacity and duplicates are checked per class **per date**.
* Pending and accepted bookings take a seat. Declined and cancelled bookings free it.
* A student cannot hold two active bookings for the same class and date, and cannot book a past date.
* Status flow: `pending -> accepted | declined | cancelled`, `accepted -> declined | cancelled`. Declined and cancelled are final.
* **Seats and time:** a class can have daily start / end times. Pending and accepted bookings hold a seat for that date. When the session ends (in the gym's `TIMEZONE`), accepted bookings become `completed`, never-approved ones become `expired`, and the class's next session shows its seats again. You cannot book or accept a session that has already ended.
* When a student reschedules, the booking returns to `pending`. An admin's reschedule keeps the status.
* A class's capacity cannot be lowered below its busiest date; a class with active bookings cannot be deleted.
* Deleting an instructor (or changing their role) leaves their classes unassigned. Deleting a student deletes their bookings.

## Plans, packs and payments

Members pay for **plans**, created by an admin under *Plans*:

* **Monthly plan**: valid for a period (for example 30 days), with a set number of classes or unlimited.
* **Class pack**: a bundle of classes (for example 10) that can be used within a number of days.

Prices are stored in kobo (N15,000 = 1500000) so there are no rounding errors.

* **Paying online (Paystack):** `POST /payments/checkout` returns a Paystack page to send the member to. When they return, `POST /payments/verify` asks Paystack what really happened; the plan is only activated after Paystack confirms the exact amount. Paystack can also notify `POST /payments/webhook` (set this URL in the Paystack dashboard) so a plan is activated even if the member closes the tab. Activation happens exactly once, however many times verify and the webhook arrive.
* **Paid at the gym:** an admin activates a plan for a member who paid in cash, by transfer or POS (`POST /admin/memberships`).
* **Setup:** put your Paystack secret key in `PAYSTACK_SECRET_KEY`. Test with Paystack's test key first.

### How bookings use plans

* With `REQUIRE_MEMBERSHIP=true` a student needs an active plan to book. A booking made with a plan is **accepted instantly** and uses one class credit (unlimited plans use none). Without a plan the student is asked to buy one (HTTP 402). With `false`, bookings without a plan wait for an admin, as before.
* **Cancellation policy:** cancel at least `CANCEL_HOURS` before the class to get the credit back. A later cancellation keeps the credit used. Admin cancellations, declines and cancelled sessions always return it. The same deadline applies to students changing a booking's date.
* **Waitlist:** when a class is full, members can queue. When a seat opens (cancellation, decline, more capacity) the first person in line who still has a valid plan is booked automatically and emailed.

## Weekly schedules and cancelled sessions

A class can run on chosen weekdays (`days_of_week`, Monday = 0). It cannot be booked on other days. An admin can cancel a single session (`POST /classes/{id}/cancellations`): everyone booked is cancelled, gets their credit back and an email.

## Emails and reminders

Members get emails for booking confirmations, declines, cancelled sessions, waitlist promotions, payment receipts, and a "your class is tomorrow" reminder (checked every 15 minutes while the API runs; set `REMINDERS_ENABLED=false` and run `python -m scripts.send_reminders` from a scheduler if you prefer). They need the `SMTP_*` settings; without them the emails are only logged.

## Google sign-in

1. Open https://console.cloud.google.com/apis/credentials, create a project, then **Create credentials > OAuth client ID > Web application**.
2. Under **Authorised JavaScript origins** add `http://localhost:5173` (and your real site address when you deploy).
3. Copy the **Client ID** into the API's `.env` as `GOOGLE_CLIENT_ID` and the front end's `.env` as `VITE_GOOGLE_CLIENT_ID`. Restart both.

A Google user with a new email gets a student account. If the email is already registered, the Google account is linked to it.

## Forgot password

`POST /auth/forgot-password` (`email`) emails a 6-digit code; `POST /auth/reset-password` (`email`, `code`, `new_password`) sets the new password.

* Codes expire after 10 minutes (`RESET_CODE_TTL_MINUTES`), stop working after 5 wrong guesses, and only the newest code is valid.
* Codes are stored hashed. You can request one every 60 seconds, at most 5 per hour.
* The reply is identical whether or not the email is registered, and the email is sent after the reply, so the response is instant and reveals nothing.
* **Email setup:** set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` (see `.env.example`). Gmail works with an App Password; for a live site use a transactional provider (Brevo, Mailgun, SendGrid, Amazon SES, Resend) on your own domain so mail does not land in spam.
* **Without SMTP settings** the code is printed in the API terminal instead (development only).
* Existing login tokens stay valid until they expire (`ACCESS_TOKEN_EXPIRE_MINUTES`) even after a reset.

## Profile pictures

`POST /users/me/avatar` (multipart field `file`; JPEG, PNG or WebP up to 2 MB) saves the image under `uploads/avatars/` (set `MEDIA_DIR` to change) and serves it at `/media/avatars/...`. Back up or mount that folder in production.

## Connecting devices

A website cannot read a phone's health data directly. Instead a user connects a device and gets a one-time **pairing token**; an automation or companion app on the phone (iOS Shortcuts, Android HTTP Shortcuts / Tasker, a future native app) sends daily data to `POST /sync/activity` with the header `X-Device-Token`. Users can also log days by hand. Direct Apple Health / Google Fit / Fitbit links would need a native app or those providers' developer approval.

## Database upgrades

On start-up the API adds any new tables, columns and indexes (never dropping or changing existing data), so an existing `fitness.db` keeps working after an update. For renames or type changes, use a migration tool such as Alembic.

## API

Log in with `POST /login` and send `Authorization: Bearer <access_token>` on protected requests. Bodies are JSON.

| Method & path | Who | Notes |
|---|---|---|
| `POST /register` | public | `name, email, password` (8+ chars) |
| `POST /login` | public | `email, password` -> `access_token, user` |
| `POST /logout` | any | tokens are stateless: discard it client-side |
| `POST /auth/google` | public | `credential` (Google ID token) |
| `POST /auth/forgot-password` | public | `email` -> emails a 6-digit code |
| `POST /auth/reset-password` | public | `email, code, new_password` |
| `GET /users/me` | any user | |
| `POST /users/me/avatar`, `DELETE /users/me/avatar` | any user | profile picture |
| `GET /instructors` | public | id + name only |
| `GET /users?role=` | admin | |
| `POST /users` | admin | any role |
| `GET /users/{id}` | self / admin | |
| `PATCH /users/{id}` | self / admin | partial; own password needs `current_password`; role: admin only |
| `DELETE /users/{id}` | admin | |
| `GET /classes`, `GET /classes/{id}` | public | |
| `GET /classes/instructor/{id}` | public | |
| `GET /classes/next-availability` | public | seats left in each class's next session |
| `GET /classes/{id}/availability?booking_date=YYYY-MM-DD` | public | capacity, booked, available |
| `POST /classes`, `PUT /classes/{id}` | admin | `title, capacity, instructor_id?, start_time?, end_time?` |
| `PUT /classes/{id}/instructor` | admin | `{"instructor_id": 3}` or `null` |
| `DELETE /classes/{id}` | admin | |
| `GET /policy` | public | booking rules (plans required? cancel hours) |
| `GET /plans` | public | active plans |
| `POST /plans`, `PUT /plans/{id}`, `DELETE /plans/{id}`, `GET /admin/plans` | admin | manage plans (prices in kobo) |
| `POST /payments/checkout`, `POST /payments/verify` | logged in | pay for a plan with Paystack |
| `POST /payments/webhook` | Paystack | signed by Paystack |
| `GET /memberships/me`, `GET /payments/me` | logged in | my plans and payments |
| `POST /admin/memberships`, `GET /admin/memberships?user_id=`, `GET /admin/payments` | admin | activate a plan paid in cash; review |
| `POST /waitlist`, `GET /waitlist/me`, `DELETE /waitlist/{id}` | student | queue for a full class |
| `GET/POST /classes/{id}/cancellations` | public / admin | cancel one session |
| `POST /bookings` | student / admin | `fitness_class_id, booking_date, student_id?` (admin only) |
| `GET /bookings?status=&fitness_class_id=&booking_date=` | any user | scoped by role |
| `GET /bookings/{id}` | owner / class instructor / admin | |
| `PATCH /bookings/{id}` | owner / admin | reschedule |
| `POST /bookings/{id}/cancel` | owner / admin | |
| `POST /bookings/{id}/accept`, `/decline` | admin | |
| `DELETE /bookings/{id}` | admin | permanent |
| `POST /devices`, `GET /devices`, `DELETE /devices/{id}` | any user | connect / list / disconnect a device |
| `GET /activity?start=&end=`, `PUT /activity/{date}`, `DELETE /activity/{id}` | any user | own daily activity |
| `POST /sync/activity` | device token | header `X-Device-Token`; up to 60 days per call |

Errors are `{"detail": "..."}` with the status: 400 bad request, 401 not logged in, 403 not allowed, 404 not found, 409 conflict (duplicate, full, wrong state), 422 invalid input.

## Notes for production

* Set a strong `SECRET_KEY`; run behind HTTPS.
* The seat-check lock protects a single server process. With several workers, use a server database (MySQL/PostgreSQL); the class row is locked with `SELECT ... FOR UPDATE` there.
* Tables are created automatically; there is no migration tool yet (add Alembic before changing the schema on a live database).
* Login has no rate limiting yet.
