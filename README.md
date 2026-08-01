# Attendance Tracking System — MVP (University CS Department)

A university-course attendance system built to fix real problems: lecturers not
knowing true course numbers at scale (450–600+ students), proxy signing, students
signing in and leaving, lost paper registers, and lecturers manipulating manual
attendance records.

## How it works

- **Sign-in:** Lecturer creates a session (course, total duration, on-time cutoff)
  and displays a QR code at the doorway/board. Students scan it as they enter.
  Sign-in within the cutoff = **Present**. After the cutoff, still before the
  session ends = **Late**.
- **Sign-out:** Near the end of class, the lecturer announces/writes a short code
  that expires in 30–60 seconds. Students who signed in but never enter this code
  are marked **Left early**.
- **Absent:** Anyone enrolled who never signs in at all is marked absent once the
  lecturer ends the session.
- **Audit trail:** Every edit a lecturer makes to a record is logged — who changed
  what, and when — so records can't be silently altered.

## Stack

- **Backend:** Django + Django REST Framework (`/attendance-system`)
- **Frontend:** React + Vite + Tailwind CSS v4 (`/attendance-frontend`)
- **Database:** SQLite for local dev (swap to PostgreSQL for production — see below)

## Running the backend locally

```bash
cd attendance-system
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data     # creates a demo lecturer + 3 students, all in CSC301
python manage.py createsuperuser    # optional, for full Django admin access
python manage.py runserver
```

Backend runs at `http://localhost:8000`. Demo login (after seeding):
- Lecturer: `drokafor` / `password123`
- Students: `franklin`, `chidi`, `amaka` / `password123`

Assign courses to lecturers and enroll students via `/admin/` (Django's built-in
admin panel) — this is intentionally where the "HOD" role's job happens for MVP,
no custom UI was built for it.

## Running the frontend locally

```bash
cd attendance-frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` and proxies `/api` requests to the Django
backend automatically (configured in `vite.config.js`).

## Tests

The backend has a full test suite proving the core logic works — on-time vs late
detection, QR expiry, duplicate sign-in prevention, sign-out expiry, the audit
trail, and permission checks:

```bash
cd attendance-system
python manage.py test attendance -v 2
```

All 11 tests pass.

## What's deliberately NOT in this MVP

Geofencing/live location, facial recognition, a native mobile app, parent
notifications, an HOD dashboard, and analytics/trend charts were all considered
and deliberately deferred — either because they add real risk (GPS spoofing is
trivial, so geofencing wouldn't actually stop cheating) or because they're not
needed to prove the core idea works. The Django backend is structured cleanly
enough that these can be added later without a rebuild.

## Deploying (when ready to test with real users)

- **Frontend** → Vercel (great fit for React/Vite)
- **Backend + database** → Railway or Render (Django needs a persistent server +
  real Postgres connection, which fits these better than Vercel's serverless model)
- Switch `DATABASES` in `config/settings.py` from SQLite to PostgreSQL using your
  hosting provider's connection details before going live.

## Known limitation (accepted tradeoff)

The sign-in QR code is static for the whole session (not rotating), so a student
could photograph it and send it to someone outside class. The sign-out code
(short-lived, announced live) and the possibility of a lecturer's manual spot
headcount are the intended checks on this — full elimination of collusion between
two willing students isn't realistic at MVP stage, and wasn't realistic with paper
either.
