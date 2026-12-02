# FitBook: Fitness Booking Front End

React + Tailwind CSS (v4) + Vite. Talks to the Fitness Booking API in the parent folder.

## Run it

You need Node.js 20 or newer.

```bash
cd frontend
npm install
cp .env.example .env        # set VITE_API_URL if the API is not on 127.0.0.1:8000
npm run dev
```

Open http://localhost:5173. Keep the API running in another terminal
(`python -m uvicorn main:app --reload --env-file .env`). The API already allows
requests from `localhost:5173` (see `CORS_ORIGINS` in the API's `.env`).

Build for production with `npm run build` (output in `dist/`).

## Who sees what

| Role | Pages |
|---|---|
| Visitor | Classes (browse), Log in, Sign up (email or Google) |
| Student | Classes (book a seat), My bookings (change date, cancel), Profile |
| Instructor | Teaching (their classes and who booked), Profile |
| Admin | Bookings (accept / decline / delete / create), Manage classes, Users, Profile |

Access is enforced by the API; the route guards here only decide what to show.

## Plans and payments

* **/plans** lists what members can buy. **Buy this plan** sends them to Paystack; Paystack brings them back to **/payment/callback**, which asks the server to confirm the payment before the plan is activated.
* Without a Paystack key on the API the plans page says "pay at the gym", and an admin activates the plan from **Plans & payments**.
* Students see their plan and classes left on the dashboard and under **My plan**.
* Admins manage plans, activate plans paid in cash, and review payments under **Plans & payments**.
* In the booking window a student with a plan is booked instantly; a full class offers the waitlist; a student without a plan is pointed to the plans page.

## Photos and Google sign-in

* **Photos:** see `public/images/README.md`. Without photos the app shows
  built-in illustrations; drop in JPGs with the listed names to replace them.
* **Google sign-in:** set `VITE_GOOGLE_CLIENT_ID` in `.env` (the same value as
  the API's `GOOGLE_CLIENT_ID`). Without it the Google button is hidden.
  Setup steps are in the main project README.

## Architecture

Each layer only talks to the layer beneath it:

```
pages/        one screen per route; composes components and hooks
components/
  ui/         generic building blocks (Button, Input, Modal, Table, ...)
  layout/     app shell (Navbar, AppLayout, PageHeader)
  classes/    class-specific components
  bookings/   booking-specific components
  users/      user-specific components
hooks/        data loading and actions (useAsyncData, useAction, useClasses, ...)
context/      app-wide state (AuthContext, ToastContext)
routes/       route table and guards (ProtectedRoute, GuestRoute)
services/     one function per API endpoint (authService, classService, ...)
api/          the HTTP client: base URL, token header, error handling
utils/        constants and formatting helpers
config/       environment settings
```

Rules of thumb: components never call `fetch`; they use hooks or services.
Only `api/httpClient.js` knows about URLs, headers and error formats.

## How things work

* **Login:** the token from `POST /login` is kept in `localStorage` and sent
  as `Authorization: Bearer ...`. On page load the app restores the session
  with `GET /users/me`. If the API answers 401, the session is cleared.
* **Errors:** API errors (`{"detail": ...}`) become readable messages, shown
  as toasts or inline.
* **Dates:** bookings use plain `YYYY-MM-DD` strings so timezones can never
  shift a day.

## Adding a feature

1. Add the endpoint function to the matching file in `services/`.
2. If a screen needs the data, add a hook in `hooks/` (use `useAsyncData`).
3. Build the pieces in `components/`, compose them in a page in `pages/`,
   and register the route in `routes/AppRoutes.jsx`.
