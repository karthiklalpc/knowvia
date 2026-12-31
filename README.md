# Knowvia — AI-Based Personal Tutor

A properly structured learning platform built from the **Knowvia Project Brief (CBSE Class 10 Science)** using **Python Django**, **PostgreSQL**, and **React Native (Android & Web)**.

> **Important:** The React Native app in `mobile_app/` is fully scaffolded and **not installed yet** (`node_modules` skipped until you approve installing it).

## Folder Structure

```text
knowvia-1/
├── .gitignore
├── README.md
├── backend/                          # Python Django + DRF + Web Portal (PostgreSQL)
│   ├── .env                          # Local PostgreSQL & admin credentials (git-ignored)
│   ├── .env.example                  # Template without secrets
│   ├── requirements.txt
│   ├── manage.py
│   ├── config/                       # Django settings, URL routing, WSGI/ASGI
│   ├── apps/
│   │   ├── accounts/                 # UserProfile roles, auth REST API, seed_knowvia command
│   │   ├── learning/                 # Institutes, Subjects, Chapters, Topics, Classes, Doubts, Settings
│   │   └── portal/                   # Home page, Admin Login, Admin Dashboard views & forms
│   ├── templates/                    # Branded HTML templates
│   └── static/                       # CSS design system & JS interactions
└── mobile_app/                       # React Native (Expo) for Android & Web (NOT installed yet)
    ├── README.md
    ├── package.json
    ├── app.json
    ├── App.js
    └── src/
        ├── config/api.js
        ├── constants/theme.js
        ├── navigation/AppNavigator.js
        ├── services/                 # apiService.js, storageService.js
        ├── components/               # Header, PrimaryButton, StatCard, RoleCard, WorkflowStepCard
        └── screens/                  # HomeScreen, AdminLoginScreen, AdminDashboardScreen
```

## PostgreSQL Configuration

- **Server:** PostgreSQL 19.0 (`127.0.0.1:5433`)
- **Database:** `knowvia_db`
- **User:** `postgres`
- **Config file:** `backend/.env`

*(Note: PostgreSQL 18 is also installed on port `5432` on this machine, so Knowvia explicitly connects to port `5433` where your configured password authenticated cleanly.)*

## Admin Login Credentials

- **URL:** `http://127.0.0.1:8000/admin-portal/login/`
- **Username:** `knowvia`
- **Password:** `12345678`

## Running the Django Web Portal & API

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_knowvia
.\.venv\Scripts\python.exe manage.py runserver 8000
```

### Key Web & API URLs

- **Home Page:** `http://127.0.0.1:8000/`
- **Admin Login:** `http://127.0.0.1:8000/admin-portal/login/`
- **Admin Dashboard:** `http://127.0.0.1:8000/admin-portal/dashboard/`
- **Django Admin:** `http://127.0.0.1:8000/django-admin/`
- **Public Overview API:** `http://127.0.0.1:8000/api/v1/learning/overview/`
- **API Login:** `POST http://127.0.0.1:8000/api/v1/auth/login/`
- **API Dashboard Summary:** `GET http://127.0.0.1:8000/api/v1/learning/dashboard/`

## Installing the React Native App Later (After Approval)

See [mobile_app/README.md](mobile_app/README.md) when you are ready to install Node.js and run `npm install`.
