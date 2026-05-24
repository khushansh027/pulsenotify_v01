# PulseNotify : Flight Price Monitor & Alert System 🛫🚨

PulseNotify watches flight prices in the background and fires a notification the moment a price drops below your target. Built with Django, Celery, Redis, and PostgreSQL.

---

## How It Works (The Big Picture)

```
User sets alert: DEL-BOM @ ₹4500
       ↓
POST /api/alerts/ → saved to DB
       ↓
Celery Beat wakes up every 60 seconds
       ↓
check_prices task runs → calls GET /api/flights/price/?route=DEL-BOM
       ↓
Mock endpoint returns { "price": 4200 }
       ↓
4200 <= 4500? YES → send_notification.delay(alert_id, 4200)
       ↓
Worker writes NotificationLog to DB, marks alert TRIGGERED
       ↓
GET /api/admin/summary/ → Admin sees the stats
```

---

## Prerequisites — Install These First

Before you touch any code, make sure these are installed on your machine:

| Tool | Why you need it | Download |
|------|-----------------|----------|
| Python 3.11+ | Runs Django | https://python.org |
| Docker Desktop | Runs PostgreSQL + Redis | https://docker.com |
| uv | Fast Python package manager | `pip install uv` |
| Postman | Testing the API | https://postman.com |
| PGAdmin 4 | Viewing database tables | https://pgadmin.org |

---

## Step-by-Step Setup (Do These In Order)

### Step 1 — Unzip and Open the Project

1. Unzip `pulsenotify.zip` anywhere on your computer
2. Open the `pulsenotify/` folder in VS Code (or your IDE)
3. Open a terminal inside that folder, all commands below run from here

---

### Step 2 — Start Docker (PostgreSQL + Redis)

Docker runs your database and Redis message broker as containers.
You need both running before Django can connect to them.

```bash
docker-compose up -d
```

The `-d` flag runs them in the background (detached mode).

**Verify they started:**
```bash
docker ps
```
You should see two containers: `postgres:15` and `redis:7-alpine`.

> **Troubleshooting:** If Docker says "port already in use", something else is using port 5432 or 6379.
> Stop it, or change the port in `docker-compose.yml` and `.env`.

---

### Step 3 — Create a Virtual Environment

A virtual environment is an isolated Python sandbox, the packages installed here don't affect the rest of your computer.

```bash
uv venv .venv
```

**Activate it:**

- macOS / Linux:
  ```bash
  source .venv/bin/activate
  ```
- Windows (PowerShell):
  ```bash
  .venv\Scripts\Activate.ps1
  ```
- Windows (Command Prompt):
  ```bash
  .venv\Scripts\activate.bat
  ```

You'll know it's active when you see `(.venv)` at the start of your terminal prompt.

---

### Step 4 — Install Dependencies

```bash
uv pip install -r requirements.txt
```

This installs Django, DRF, SimpleJWT, Celery, Redis client, and everything else — all pinned to exact versions.

---

### Step 5 — Set Up Your .env File

The `.env` file holds all secrets and database credentials. It's already included in the zip (never commit it to GitHub).

Open `.env` and verify it looks like this. No changes needed for local dev:

```
SECRET_KEY=django-insecure-pulsenotify-dev-key-change-in-production
DJANGO_SETTINGS_MODULE=pulsenotify.settings.local

DB_NAME=pulsenotify
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432

CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

---

### Step 6 — Run Migrations

Migrations create all the database tables (UserProfile, PriceAlert, NotificationLog).

```bash
python manage.py migrate
```

**Verify in PGAdmin:**
1. Open PGAdmin → Add Server → Host: `localhost`, Port: `5432`, User: `postgres`, Password: `postgres`
2. Expand the `pulsenotify` database → Schemas → public → Tables
3. You should see: `pulse_userprofile`, `pulse_pricealert`, `pulse_notificationlog`

---

### Step 7 — Run the Tests

Make sure all 3 unit tests pass before you proceed:

```bash
python manage.py test
```

Expected output:
```
...
----------------------------------------------------------------------
Ran 7 tests in 0.XXXs
OK
```

> A failing test means something is wrong. Do not proceed until they pass.

---

### Step 8 — Create an Admin User (for testing /api/admin/summary/)

```bash
python manage.py shell
```

Inside the shell, run:

```python
from django.contrib.auth.models import User
from pulse.models import UserProfile

# Create the admin user
admin = User.objects.create_user(username='admin', password='adminpass123', email='admin@example.com')

# Set their role to ADMIN
admin.profile.role = UserProfile.Role.ADMIN
admin.profile.save()

exit()
```

You'll use the `admin` / `adminpass123` credentials in Postman to get an admin JWT for scenario 12.

---

### Step 9 — Start All Three Processes

PulseNotify requires three processes running simultaneously.
**Open three separate terminal tabs/windows.** All three must stay open.

**Terminal 1 — Django development server:**
```bash
python manage.py runserver
```
This serves the API at `http://localhost:8000`

**Terminal 2 — Celery Worker:**
```bash
celery -A pulsenotify worker --loglevel=info
```
This executes `send_notification` tasks as they arrive.
Watch this terminal — you'll see task execution logs here.

**Terminal 3 — Celery Beat (scheduler):**
```bash
celery -A pulsenotify beat --loglevel=info
```
This wakes up `check_prices` every 60 seconds automatically.
Watch this terminal, you'll see `check_prices` firing on schedule.

> **All three must be running at the same time.** If Beat is off, prices are never checked.
> If Worker is off, notifications are never written.

---

### Step 10 — Load the Postman Collection

1. Open Postman
2. Click **Import** → select `PulseNotify.postman_collection.json`
3. Run the requests in order (1 → 13)

**Important for scenario 12 (Admin summary):**
- Run scenario 3 (Login) with username `admin` / password `adminpass123`
- Copy the `access` token from the response
- In Postman, set the collection variable `admin_token` to this value

**To watch Celery in action (scenario 13):**
1. Complete scenario 6 → create a price alert with `threshold_price: 9999`
   (setting it to 9999 guarantees the mock price will always be below the threshold)
2. Wait up to 60 seconds
3. Watch Terminal 2 → you'll see `send_notification` arrive
4. Check PGAdmin → `pulse_notificationlog` table → a new row should appear

---

## Project Structure

```
pulsenotify/
│
├── manage.py                     # Django entry point
├── requirements.txt              # All dependencies, pinned
├── docker-compose.yml            # PostgreSQL + Redis containers
├── .env                          # Secrets (never commit this)
├── .env.example                  # Safe template to commit
├── .gitignore
├── PulseNotify.postman_collection.json
│
├── pulsenotify/                  # Django project config
│   ├── __init__.py               # Imports Celery app on startup
│   ├── celery.py                 # Celery app definition
│   ├── urls.py                   # Root URL router
│   ├── wsgi.py
│   └── settings/
│       ├── __init__.py
│       ├── base.py               # Shared config (JWT, Celery, apps)
│       ├── local.py              # Dev: DEBUG=True, local DB
│       └── production.py         # Prod: DEBUG=False
│
└── pulse/                        # The main app
    ├── __init__.py
    ├── apps.py                   # AppConfig — connects signals on startup
    ├── models.py                 # UserProfile, PriceAlert, NotificationLog
    ├── serializers.py            # Input validation and output formatting
    ├── views.py                  # All 7 API endpoints
    ├── urls.py                   # URL → view mapping
    ├── permissions.py            # IsAdminUser custom permission
    ├── signals.py                # Auto-create UserProfile on User creation
    ├── tasks.py                  # check_prices + send_notification (Celery)
    ├── tests.py                  # 3 required unit tests
    └── migrations/
        ├── __init__.py
        └── 0001_initial.py
```

---

## API Reference

| # | Method | Endpoint | Auth | Description |
|---|--------|----------|------|-------------|
| 1 | POST | `/api/auth/register/` | Public | Create account, returns JWT |
| 2 | POST | `/api/auth/login/` | Public | Login, returns JWT |
| 3 | GET | `/api/alerts/` | JWT | List your own alerts |
| 4 | POST | `/api/alerts/` | JWT | Create a price alert |
| 5 | DELETE | `/api/alerts/<id>/` | JWT | Deactivate an alert |
| 6 | GET | `/api/flights/price/?route=DEL-BOM` | Public | Mock price feed |
| 7 | GET | `/api/admin/summary/` | JWT + Admin | Platform statistics |

---

## Tests
### - Test Passing
![Tests Passing](screenshots/test_ok.png)

---

## Common Errors & Fixes

**`django.db.utils.OperationalError: could not connect to server`**
→ Docker isn't running. Run `docker-compose up -d` first.

**`ModuleNotFoundError: No module named 'celery'`**
→ Virtual environment isn't activated. Run `source .venv/bin/activate`.

**`redis.exceptions.ConnectionError`**
→ Redis container isn't running. Run `docker ps` to check, then `docker-compose up -d`.

**Celery Beat fires but no NotificationLog appears**
→ Make sure your alert's `threshold_price` is higher than the route's max price in `MOCK_PRICES`.
  For DEL-BOM, the max is 7000 — set threshold to 9999 to guarantee a trigger.

**Scenario 12 (admin summary) returns 403**
→ The token you're using belongs to a regular user. Follow Step 8 to create an admin user and get their token.
