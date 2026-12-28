# APIForge

APIForge is an API management and developer platform. Phase 1 establishes the Django foundation: PostgreSQL, environment-based settings, Django REST Framework, logging, a health endpoint, and automated tests.

## Requirements

- Python 3.12
- PostgreSQL 18 (or another supported local PostgreSQL)
- A virtual environment

## Setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` with your local PostgreSQL password and a long `DJANGO_SECRET_KEY`.

Create the database:

```powershell
psql -U postgres -c "CREATE DATABASE apiforge;"
```

Apply migrations and start the server:

```powershell
python manage.py migrate
python manage.py runserver 127.0.0.1:8005
```

Port `8005` is used so APIForge does not collide with other local services on `8000`.

Health check:

```http
GET http://127.0.0.1:8005/api/v1/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "apiforge",
  "database": "up"
}
```

## Tests

```powershell
pytest
```

## Developer authentication

JWT authenticates developers and administrators. API keys are a separate mechanism and will be introduced later for client applications.

Register:

```http
POST http://127.0.0.1:8005/api/v1/auth/register
Content-Type: application/json

{
  "email": "dev@example.com",
  "password": "StrongPass123!",
  "full_name": "Example Developer"
}
```

Login:

```http
POST http://127.0.0.1:8005/api/v1/auth/login
Content-Type: application/json

{
  "email": "dev@example.com",
  "password": "StrongPass123!"
}
```

Profile:

```http
GET http://127.0.0.1:8005/api/v1/auth/profile
Authorization: Bearer <access_token>
```

Public registration always creates a `developer` account. Administrator accounts are created separately.

The full architecture, API keys, gateway, and analytics documentation will be completed in later phases.
