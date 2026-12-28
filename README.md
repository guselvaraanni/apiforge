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

## Application management

A developer owns one or more applications. Ownership is taken from the JWT user and cannot be set by the client.

```http
POST http://127.0.0.1:8005/api/v1/applications
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Shopping Mobile App",
  "description": "Mobile client for catalog APIs"
}
```

```http
GET http://127.0.0.1:8005/api/v1/applications
Authorization: Bearer <access_token>
```

Developers see only their own applications. Administrators can list every application. `DELETE` deactivates an application instead of removing its row.

## API registry

Registered APIs describe the internal Products, Customers, and Orders handlers. Client applications will call those handlers through the gateway in a later phase.

```http
GET http://127.0.0.1:8005/api/v1/apis
Authorization: Bearer <access_token>
```

Only administrators can create or update registered APIs.

Relationships in this phase:

- One developer owns many applications.
- Each application belongs to one developer.
- Products, Customers, and Orders are sample catalog tables used by the internal handlers.
- One customer can have many orders.

## API access management

An application must request access to a registered API. Access starts as `pending` and becomes usable only after an administrator approves it.

```http
POST http://127.0.0.1:8005/api/v1/applications/1/access-requests
Authorization: Bearer <developer_access_token>
Content-Type: application/json

{
  "api_id": 1
}
```

```http
GET http://127.0.0.1:8005/api/v1/access-requests
Authorization: Bearer <admin_access_token>
```

```http
POST http://127.0.0.1:8005/api/v1/access-requests/1/approve
Authorization: Bearer <admin_access_token>
```

Administrators can also reject a pending request or revoke approved access:

```http
POST http://127.0.0.1:8005/api/v1/access-requests/1/reject
POST http://127.0.0.1:8005/api/v1/applications/1/permissions/1/revoke
```

```http
GET http://127.0.0.1:8005/api/v1/applications/1/permissions
Authorization: Bearer <developer_access_token>
```

Only `approved` access will be accepted by the gateway in a later phase. Pending, rejected, and revoked records do not grant permission.

## API key management

JWT authenticates developers. API keys authenticate client applications. A key can be generated only after the application is active and has at least one approved API grant.

```http
POST http://127.0.0.1:8005/api/v1/applications/1/keys
Authorization: Bearer <developer_access_token>
Content-Type: application/json

{
  "name": "Primary key"
}
```

The raw key is returned only in this create response, or later during regeneration. List endpoints return metadata such as `key_prefix`, never the original key or its hash.

```http
GET http://127.0.0.1:8005/api/v1/applications/1/keys
DELETE http://127.0.0.1:8005/api/v1/keys/1
POST http://127.0.0.1:8005/api/v1/keys/1/regenerate
```

Keys are generated with Python `secrets`, stored as HMAC-SHA256 hashes, and can expire or be revoked. Regenerating a key replaces the stored hash immediately, so the previous key stops working.

## API gateway

Client applications call protected APIs through the gateway with an API key. JWT is not accepted on gateway routes.

```http
GET http://127.0.0.1:8005/api/v1/gateway/products
X-API-Key: <generated_api_key>
```

The same pattern applies to `/api/v1/gateway/customers` and `/api/v1/gateway/orders`.

The gateway:

1. Extracts `X-API-Key`.
2. Validates the key hash, revocation, and expiration.
3. Loads the owning application.
4. Resolves the registered API from the route slug.
5. Checks that access is approved.
6. Dispatches only to an internal handler from the explicit handler map.

Unknown routes are rejected. The gateway does not proxy user-supplied URLs.

## Rate limiting

Each application has a fixed-window limit, defaulting to 100 requests per minute and 1,000 requests per hour. Administrators can change those values.

```http
GET http://127.0.0.1:8005/api/v1/applications/1/rate-limit
Authorization: Bearer <access_token>
```

```http
PUT http://127.0.0.1:8005/api/v1/applications/1/rate-limit
Authorization: Bearer <admin_access_token>
Content-Type: application/json

{
  "requests_per_minute": 100,
  "requests_per_hour": 1000,
  "is_enabled": true
}
```

The gateway increments counters only after API key, application, API, and permission checks succeed. Counter rows are locked with `select_for_update()` so concurrent requests cannot overshoot the limit. When the limit is exceeded, the gateway returns `429` with `Retry-After` and `X-RateLimit-*` headers.

A fixed window can allow a burst at the boundary between two windows, and every allowed request writes to PostgreSQL. That is acceptable for the current local implementation.

## Usage tracking and analytics

Every gateway call writes an `APIUsageLog` row with application, API, method, path, status, duration, success flag, and error code. Raw API keys and sensitive headers are never stored.

```http
GET http://127.0.0.1:8005/api/v1/analytics/overview
Authorization: Bearer <access_token>
```

```http
GET http://127.0.0.1:8005/api/v1/analytics/applications/1
Authorization: Bearer <access_token>
```

```http
GET http://127.0.0.1:8005/api/v1/analytics/apis/1
Authorization: Bearer <admin_access_token>
```

Optional query parameters: `start` and `end` as ISO-8601 datetimes. Developers see usage for their own applications. Administrators can also query per-API analytics.

## Security behaviour

- `DJANGO_SECRET_KEY` and `API_KEY_HASH_SECRET` are both required. The server refuses to start without them.
- Login is limited to 10 attempts per minute for each client IP address (`LOGIN_RATE_LIMIT`). The count is held in memory by each server process, so running several processes raises the effective limit.
- `X-Forwarded-For` is ignored unless `TRUSTED_PROXY_COUNT` is set.
- API keys stop working when the key is revoked or expired, the application is inactive, the API access is revoked, or the owner's account is disabled.
- Deactivating an application permanently revokes its keys, through either `PUT` or `DELETE`.
- Regenerating an expired key requires a new `expires_at`. Sending `"expires_at": null` removes the expiration.
- Handler failures return a generic `internal_error`. Details are written only to the server log.
- Set `DJANGO_HTTPS_ONLY=True` when serving over HTTPS. It enables the HTTPS redirect, secure cookies, and HSTS.

The full architecture documentation will be completed in later phases.
