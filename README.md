# Attendance Tracking System — MVP (University CS Department)

A university-course attendance system built to fix real problems: lecturers not
knowing true course numbers at scale (450–600+ students), proxy signing, students
signing in and leaving, lost paper registers, and lecturers manipulating manual
attendance records.

## Overview

This is a Minimum Viable Product (MVP) attendance tracking system designed for
university CS departments. The system enables lecturers to take attendance via QR
code sign-in/sign-out, with automatic marking of Present/Late/Left early/Absent
statuses. An audit trail logs all record changes for accountability.

The system is intentionally scoped to prove the core attendance-taking concept
without implementing higher-risk features like geofencing or facial recognition.

## Features (as implemented in code)

From code analysis, the following features exist:

- **QR code sign-in:** Lecturer creates a session with an on-time cutoff; students
  scan QR code upon entry. Sign-in within cutoff = Present, after cutoff but before
  session ends = Late.
- **Sign-out code:** Near class end, lecturer announces a short-lived code (expires
  in 30–60 seconds). Students who signed in but never enter this code are marked
  Left early.
- **Automatic absent marking:** Anyone enrolled who never signs in at all is marked
  absent once the lecturer ends the session.
- **Audit trail:** Every edit a lecturer makes to an attendance record is logged —
  who changed what, and when — so records cannot be silently altered.
- **User roles:** System supports Lecturer and Student roles via custom User model.
- **Admin course assignment:** Lecturers and courses are assigned via Django's
  built-in admin panel (HOD role responsibility).

Features deliberately deferred (not implemented in this MVP):
- Geofencing/live location tracking
- Facial recognition
- Native mobile app
- Parent notifications
- HOD dashboard
- Analytics/trend charts

## Tech Stack

### Backend

- **Framework:** Django 6.0.7 + Django REST Framework 3.17.1
- **Database:** SQLite for local development (db.sqlite3)
  - **Note:** Production requires PostgreSQL — see deployment section
- **API:** Django REST Framework with Session and Token authentication
- **CORS:** django-cors-headers configured for local development
- **Environment:** python-decouple for .env configuration
- **Management commands:** Custom `seed_demo_data` command for demo accounts

### Frontend

- **Framework:** React ^19.2.7 + Vite ^8.1.1
- **Styling:** Tailwind CSS ^4.3.2
- **Development:** npm-based dev server with proxy configuration
- **Proxy:** Vite configured to proxy `/api` requests to Django backend
- **API base URL:** `http://localhost:8000` (proxied from `/api`)

### Development Environment

- **Python:** 3.12+ (required for Django 6.0.7)
- **Node.js:** Latest LTS (for React/Vite/Tailwind)
- **OS:** Windows (tested/confirmed)

## Setup Steps (Windows)

### Prerequisites

- **Python 3.12+** installed and added to PATH
- **Node.js** (Latest LTS) installed and added to PATH
- **Git** (optional, for cloning)

### Backend Setup

1. **Navigate to backend folder:**
   ```
   cd "c:\Users\PC\Desktop\attendance app\attendance-system"
   ```

2. **Create and activate virtual environment:**
   ```
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. **Install Python dependencies:**
   ```
   pip install -r requirements.txt
   ```
   *Requirements include: Django==6.0.7, djangorestframework==3.17.1,
   django-cors-headers==4.9.0, psycopg2-binary==2.9.12,
   python-decouple==3.8*

4. **Create your .env file:**
   Run the following commands:
   ```
   copy .env.example .env
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
   Set `SECRET_KEY` in `.env` to the generated value.

5. **Run database migrations:**
   ```
   python manage.py migrate
   ```
   *This creates the SQLite database (db.sqlite3) and all required tables.*

6. **Seed demo data (optional but recommended):**
   ```
   python manage.py seed_demo_data
   ```
   *This creates a demo lecturer + 3 students, all in CSC301, with passwords
   set to `password123`.*
   ```
   python manage.py createsuperuser
   ```
   *Optional, for full Django admin access.*

7. **Start the backend server:**
   ```
   python manage.py runserver
   ```
   *Backend will start at `http://127.0.0.1:8000`*

### Frontend Setup

1. **Navigate to frontend folder:**
   ```
   cd "c:\Users\PC\Desktop\attendance app\attendance-frontend"
   ```

2. **Install npm dependencies:**
   ```
   npm install
   ```
   *Installs: React, Vite, Tailwind CSS v4, and related dependencies*

3. **Start the frontend development server:**
   ```
   npm run dev
   ```
   *Frontend will start at `http://localhost:5173`*

4. **Verify frontend-backend connection:**
   - The Vite dev server proxies `/api` requests to `http://localhost:8000`
   - Log in with demo credentials (franklin/chidi/amaka / password123)
   - API calls should succeed without CORS errors

```
attendance-app/
├── attendance-system/          # Django Backend
│   ├── manage.py              # Django CLI entry point
│   ├── config/
│   │   ├── settings.py        # Django settings (SQLite, CORS, etc.)
│   │   ├── urls.py            # URL configuration
│   │   ├── wsgi.py            # WSGI application
│   │   └── asgi.py            # ASGI application
│   ├── attendance/            # Django app
│   │   ├── models.py          # User, Course, Session, Attendance models
│   │   ├── views.py           # API endpoints
│   │   ├── urls.py            # App URL patterns
│   │   ├── admin.py           # Admin panel configuration
│   │   └── management/
│   │       └── commands/
│   │           └── seed_demo_data.py  # Demo data seeder
│   ├── db.sqlite3             # SQLite database (created after migrate)
│   ├── requirements.txt       # Python dependencies
│   └── README.md              # This file
│
└── attendance-frontend/        # React + Vite + Tailwind Frontend
    ├── package.json           # npm dependencies (React, Vite, Tailwind)
    ├── vite.config.js         # Vite config with API proxy
    ├── index.html             # HTML entry point
    ├── src/
    │   ├── main.jsx           # React entry point
    │   ├── App.jsx            # Root component
    │   ├── index.css          # Global styles (Tailwind base)
    │   ├── components/        # UI components
    │   │   └── ui/          # shadcn-ui component library
    │   ├── pages/             # Page components
    │   │   ├── Login.jsx
    │   │   ├── Activate.jsx
    │   │   ├── StudentDashboard.jsx
    │   │   └── LecturerDashboard.jsx
    │   └── ...
    └── package-lock.json      # Locked dependency versions
```

## Ports

| Service | Port | Purpose |
|---------|------|---------|
| Django Backend | **8000** | `python manage.py runserver` |
| React Frontend | **5173** | `npm run dev` (Vite dev server) |
| API Proxy | Frontend→Backend | `http://localhost:5173/api` → `http://localhost:8000/api` |

**Important:** The `config/settings.py` CORS configuration currently lists:
- `http://localhost:3000`
- `http://127.0.0.1:3000`

But the frontend runs at `http://localhost:5173`. If you encounter CORS errors,
update `CORS_ALLOWED_ORIGINS` in `config/settings.py` to include `http://localhost:5173`.

## Known Limitations (from code review)

Based on code analysis, the following limitations exist in this MVP:

1. **Static QR code:** The sign-in QR code is static for the whole session
   (not rotating). A student could photograph it and send it to someone outside
   class. The sign-out code (short-lived, announced live) and manual spot headcount
   are the intended checks on this.

2. **CORS misconfiguration:** `config/settings.py` lists CORS allowed origins
   as `http://localhost:3000` and `http://127.0.0.1:3000`, but the frontend
   runs at `http://localhost:5173`. This will cause API request failures until
   corrected.

3. **No authentication guard on QR:** Anyone with the QR code can sign in,
   including people not enrolled in the course. No geofencing or identity
   verification beyond the QR code.

4. **SQLite not suitable for production:** `db.sqlite3` is configured for local
   development only. Production deployment requires PostgreSQL.

5. **Demo data only 3 students:** The `seed_demo_data` command creates only 3
   student accounts (franklin, chidi, amaka). Real courses have 450–600+ students.

6. **Admin-only course enrollment:** Course assignment and student enrollment
   must be done via Django admin panel (`/admin/`). No custom UI was built for
   this in the MVP.


   
   8. **Tailwind CSS v4 migration:** The project lists Tailwind CSS v4 but may
   require plugin adjustments for compatibility with the Vite configuration.


   

## Deployment Notes

- **Frontend:** Vercel is a good fit for React/Vite projects. Build with
  `npm run build` and deploy the `dist` output.
- **Backend:** Django needs a persistent server with persistent database.
  Railway or Render are suitable hosts. Switch `DATABASES` in
  `config/settings.py` from SQLite to PostgreSQL using your hosting provider's
  connection details.
- **Environment variables:** Ensure `.env` file is created with proper
  configuration before deployment. Do not commit `.env` to version control.
- **Static files:** Collect static files with `python manage.py collectstatic`
  before deploying to production.


```
