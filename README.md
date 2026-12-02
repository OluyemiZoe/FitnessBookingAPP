# Fitness Booking App

A full-stack web app for running a gym or fitness studio. Members browse classes, buy plans and book sessions; instructors see who is coming; admins manage classes, plans, bookings and payments.

<!-- CI badge: replace YOUR_USERNAME, then remove these comment marks
[![CI](https://github.com/YOUR_USERNAME/fitness-booking-app/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/fitness-booking-app/actions)
-->

<!-- Screenshots: add your images to docs/screenshots/, then remove these comment marks
| Classes | Dashboard |
|---|---|
| ![Classes](docs/screenshots/classes.png) | ![Dashboard](docs/screenshots/dashboard.png) |
| Plans | Admin: plans and payments |
| ![Plans](docs/screenshots/plans.png) | ![Admin](docs/screenshots/admin-plans.png) |
-->

## Features

**Members**
- Sign up and log in with email or **Google**; forgot-password with an emailed 6-digit code; profile pictures
- Browse classes with **live seats left**, weekly schedules and instructor info
- Buy **monthly plans or class packs** online with **Paystack**; bookings use plan credits and are accepted instantly
- **Waitlist** for full classes: the first person in line is booked automatically when a seat opens
- Cancellation policy (credit returned when cancelling in time), email confirmations and "your class is tomorrow" reminders
- Fitness tracking: connect a device (pairing token and sync API), log activity by hand, see history charts

**Instructors**: see their classes and who has booked them.

**Admins**: manage classes (schedules, capacity, instructors), cancel single sessions, manage plans, activate plans paid in cash or by transfer, review bookings and payments, manage users and roles.

## Tech stack

| Area | Technology |
|---|---|
| Backend | Python, FastAPI, SQLModel / SQLAlchemy, Pydantic |
| Database | SQLite (development); MySQL or PostgreSQL supported through `DATABASE_URL` |
| Auth and security | Argon2 password hashing, JWT access tokens, Google ID-token verification, role checks on every request |
| Payments | Paystack (server-side verification and signed webhook) |
| Email | SMTP (standard library), sent on a background thread |
| Frontend | React 19, React Router 7, Tailwind CSS v4, Vite 7 |
| Testing | pytest (unit and integration) |
| Tooling | GitHub Actions CI, Swagger UI at `/docs` |

## Architecture

```
Backend (this folder)
  routers/        HTTP endpoints: thin, they call a service
  services/       business rules and permissions
  repositories/   database queries
  models/         database tables
  schemas/        request / response validation

frontend/src
  api/            HTTP client (base URL, token, errors)
  services/       one function per API endpoint
  hooks/          data loading and actions
  context/        login state, toasts
  components/     ui, layout and feature components
  pages/          one screen per route
  routes/         route table and role guards
```

Permissions are enforced on the server. Money is stored in kobo (integers), and a payment is only accepted after the server confirms the exact amount with Paystack, exactly once.

## Getting started

Requires Python 3.13+ and Node.js 20+.

**1. Backend**
```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                 # then set SECRET_KEY (see the comments inside)
python -m scripts.create_admin --name "Your Name" --email you@example.com
python -m scripts.seed_demo_classes  # optional sample classes
python -m scripts.seed_demo_plans    # optional sample plans
python -m uvicorn main:app --reload --env-file .env
```
API docs: http://127.0.0.1:8000/docs

**2. Frontend** (in a second terminal)
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open http://localhost:5173

**3. Tests**
```bash
python -m pytest
```

## Configuration

Everything is set through environment variables (see `.env.example`): database, secret key, CORS origins, email (SMTP), Google sign-in, Paystack, booking rules (`REQUIRE_MEMBERSHIP`, `CANCEL_HOURS`) and reminders. Real secrets live in `.env`, which is never committed.

## Documentation

- [Backend and API reference](docs/BACKEND.md)
- [Frontend guide](frontend/README.md)

## Roadmap

- [x] Accounts, roles, Google sign-in, password reset by email
- [x] Classes, weekly schedules, cancelled sessions, live availability
- [x] Plans, class credits, Paystack payments, cancellation policy
- [x] Waitlist, booking emails and reminders
- [ ] QR check-in and attendance
- [ ] Admin analytics and CSV export
- [ ] Login rate limiting, "log out everywhere"
- [ ] Privacy and terms pages, account deletion and data export
- [ ] Goals, streaks, body metrics, class ratings, installable app (PWA)
- [ ] Deployment guide

## Known limitations

- Payments are integrated with Paystack's test and live modes but should be tried with a test key before going live.
- A phone or watch cannot push health data to a website by itself: devices sync through an automation or companion app that calls the sync API.
- Schema upgrades are additive only (new tables and columns); there is no full migration tool yet.

## Author

Built by **Oluyemi Zoe**, developed with AI pair-programming (code review and generation), and run, tested and debugged locally.

## License

[MIT](LICENSE)
