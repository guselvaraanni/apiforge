# APIForge

APIForge is a shared API gateway and dashboard for companies that offer APIs to their customers. It handles API keys, access control, rate limits and request logs in one place.

> **Version 2 is in progress.** The sections down to [Roadmap](#roadmap) describe what we are building. The [current version](#current-version-v1) below them is what runs today.

## The problem we are solving

When a company shares its APIs with customers or partners, it has to answer the same questions for every service:

- Who is calling this API?
- Are they allowed to use it?
- Are they calling it too often?
- What happened when a request failed?

Building this separately in each service takes time and leads to mistakes. APIForge puts one gateway in front of all of them. A company connects once, gives each customer an API key, and watches all traffic from one dashboard. New endpoints are discovered automatically.

## How it will work

```mermaid
flowchart LR
    C[Customer] -->|API key| G[APIForge gateway]
    G --> S[ShopEasy]
    G --> M[MediCare]
    G --> L[LearnHub]
    G --> DB[(Logs)]
    A[Admin] --> D[Dashboard]
    D --> DB
```

1. A super admin registers a client app, such as ShopEasy.
2. APIForge reads the app's API description and lists its services and endpoints.
3. The app admin adds a customer, chooses which services they can use, and creates an API key.
4. The customer calls `/gateway/shopeasy/products` with that key.
5. The gateway checks the key, access and limits, forwards the request, and logs the result.

## Planned features

- Separate API keys for each customer of a client app
- Automatic endpoint discovery from OpenAPI files and live traffic
- Limits per customer and per service, plus monthly quotas
- Request logs, step-by-step gateway logs and audit logs
- One dashboard with super admin, app admin and viewer roles
- Three demo apps: ShopEasy, MediCare and LearnHub

## Roadmap

| Phase | Goal |
|---|---|
| 0 | Plan and cleanup |
| 1 | Accounts and roles |
| 2 | Demo apps |
| 3 | Client apps and endpoints |
| 4 | Consumers and keys |
| 5 | Gateway |
| 6 | Limits and quotas |
| 7 | Logs and analytics |
| 8 | Dashboard |
| 9 | Demo data, tests and docs |

See [PLAN.md](PLAN.md) for the architecture, diagrams and every sub-phase.

---

# Current version (v1)

APIForge is an API management platform built with Django REST Framework and PostgreSQL. Developers register applications, request access to APIs, and generate API keys. A gateway then checks every API call: is the key valid, is access approved, and is the application within its request limit?

![APIForge architecture](docs/architecture.svg)

**Contents**

- [Overview](#overview): [problem](#the-problem), [features](#features), [technology](#technology), [JWT and API keys](#jwt-and-api-keys)
- [Getting started](#getting-started): [install](#install), [configuration](#configuration), [try it](#try-it), [tests](#run-the-tests)
- [How it works](#how-it-works): [architecture](#architecture), [access flow](#from-registration-to-first-call), [API keys](#api-keys), [gateway](#gateway-request-flow), [rate limiting](#rate-limiting), [analytics](#usage-tracking-and-analytics), [database](#database)
- [API reference](#api-reference): [endpoints](#endpoints), [examples](#examples), [errors](#errors)
- [Security](#security)
- [Limitations and next steps](#limitations-and-next-steps)

## Overview

### The problem

When a company shares its APIs with many applications, it needs to know:

- who is calling each API
- which APIs each application is allowed to use
- how to cut off a leaked key without affecting anyone else
- how to stop one application from overloading the system
- how much each application uses, and which requests fail

Building this into every API separately leads to repeated, inconsistent code. APIForge puts it in one place.

This is API *management*: it controls access to APIs that live inside the platform. It doesn't call third-party services.

### Features

| Area | What it does |
|---|---|
| Accounts | Registration, JWT login, and `super_admin`, `app_admin` and `viewer` roles |
| Applications | Each developer manages only their own applications |
| API registry | Administrators manage the list of available APIs |
| Access control | Applications request access; administrators approve, reject, or revoke it |
| API keys | Generated securely, stored as a hash, shown once, with expiry, revocation, and regeneration |
| Gateway | One entrance that checks each request before running API code |
| Rate limiting | Limits per minute and per hour for each application, correct under concurrent requests |
| Analytics | Request counts by API, application, day, and outcome |
| API documentation | Interactive Swagger UI and an OpenAPI schema |

### Technology

| Tool | Why it is used |
|---|---|
| Python 3.12 and Django 5.2 | Provides the ORM, migrations, password hashing, and admin site |
| Django REST Framework | Handles input validation, permissions, and JSON responses |
| Simple JWT | Adds JWT login to Django REST Framework |
| PostgreSQL | Its row locks keep rate-limit counters correct when requests arrive together |
| drf-spectacular | Generates the OpenAPI documentation from the code |
| pytest and pytest-django | Run the unit and integration tests |

### JWT and API keys

APIForge uses two credentials, for two different callers:

| | JWT | API key |
|---|---|---|
| Identifies | A person: a developer or administrator | A client application |
| Used for | Managing applications, keys, and access | Calling APIs through the gateway |
| Header | `Authorization: Bearer <token>` | `X-API-Key: <key>` |
| Lifetime | 30 minutes; the refresh token lasts 1 day | Until it expires or is revoked |
| Obtained from | `POST /auth/login` | `POST /applications/{id}/keys` |

They are not interchangeable. The gateway ignores JWTs, and the management API ignores API keys.

## Getting started

You need Python 3.12 and PostgreSQL. The commands below are for Windows PowerShell.

### Install

**1. Get the code and install the packages**

```powershell
git clone https://github.com/guselvaraanni/apiforge.git
cd apiforge
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux, use `python3.12 -m venv .venv` and `source .venv/bin/activate`.

**2. Create a database and a user for it**

Open `psql -U postgres` and run the following, with your own password:

```sql
CREATE ROLE apiforge LOGIN PASSWORD 'choose-a-password' CREATEDB;
CREATE DATABASE apiforge OWNER apiforge;
```

`CREATEDB` lets the tests create their temporary database.

**3. Create the settings file**

```powershell
copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Run the second command twice. Put one value in `DJANGO_SECRET_KEY` and the other in `API_KEY_HASH_SECRET`, then set `POSTGRES_PASSWORD`.

**4. Create the tables, an administrator, and start the server**

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8005
```

`migrate` also adds the Products, Customers, and Orders APIs with sample data. `createsuperuser` creates an account with the `super_admin` role.

| Page | Address |
|---|---|
| Health check | http://127.0.0.1:8005/api/v1/health |
| Swagger UI (loads its assets from the internet) | http://127.0.0.1:8005/api/v1/docs |
| OpenAPI schema | http://127.0.0.1:8005/api/v1/schema |
| Django admin | http://127.0.0.1:8005/admin/ |

### Configuration

Settings are read from `.env`, which is never committed.

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | required | Signs JWTs and sessions |
| `API_KEY_HASH_SECRET` | required | Hashes API keys. Changing it makes every existing key invalid |
| `DJANGO_DEBUG` | `False` | Shows detailed error pages. Use `True` only on your own machine |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Host names the server accepts |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | see `.env.example` | Database connection |
| `LOGIN_RATE_LIMIT` | `10/minute` | Login attempts for each IP address |
| `TRUSTED_PROXY_COUNT` | `0` | Reverse proxies in front of the app |
| `DJANGO_HTTPS_ONLY` | `False` | Turns on HTTPS redirects, secure cookies, and HSTS |
| `DJANGO_HSTS_SECONDS` | `3600` | HSTS duration when HTTPS is on |
| `LOG_LEVEL` | `INFO` | Amount of logging |

### Try it

This script goes from a new account to a working gateway call. Keep the server running, open a second PowerShell window, and set the administrator's email and password to the ones you created.

```powershell
$base = "http://127.0.0.1:8005/api/v1"
$adminEmail = "admin@example.com"
$adminPassword = "your-admin-password"

function Send($method, $path, $body, $headers = @{}) {
    $json = if ($body) { $body | ConvertTo-Json } else { $null }
    Invoke-RestMethod "$base$path" -Method $method -Headers $headers -ContentType "application/json" -Body $json
}

# 1. Register a developer and log in
Send Post "/auth/register" @{ email = "dev@example.com"; password = "StrongPass123!"; full_name = "Example Developer" }
# New accounts are read-only viewers, so promote this one.
.\.venv\Scripts\python.exe manage.py shell -c "from apps.developers.models import Developer; Developer.objects.filter(email='dev@example.com').update(role='app_admin')"
$login = Send Post "/auth/login" @{ email = "dev@example.com"; password = "StrongPass123!" }
$dev = @{ Authorization = "Bearer $($login.access)" }

# 2. Create an application and request access to the Products API
$app = Send Post "/applications" @{ name = "Shopping Mobile App" } $dev
$products = (Send Get "/apis" $null $dev) | Where-Object slug -eq "products"
$access = Send Post "/applications/$($app.id)/access-requests" @{ api_id = $products.id } $dev

# 3. Approve the request as the administrator
$login = Send Post "/auth/login" @{ email = $adminEmail; password = $adminPassword }
$admin = @{ Authorization = "Bearer $($login.access)" }
Send Post "/access-requests/$($access.id)/approve" $null $admin

# 4. Generate an API key and call the gateway with it
$key = Send Post "/applications/$($app.id)/keys" @{ name = "Primary key" } $dev
$result = Send Get "/gateway/products" $null @{ "X-API-Key" = $key.api_key }
$result.data
```

The last line prints the three sample products.

### Run the tests

```powershell
pytest                          # everything
pytest tests/test_gateway.py    # one file
```

The tests use a temporary PostgreSQL database, so your own data isn't touched. They cover the main cases for login and roles, ownership, access approval, API keys, gateway checks, rate limits and analytics.

To check that the API documentation still matches the code:

```powershell
python manage.py spectacular --validate --fail-on-warn --file schema.yml
```

## How it works

### Architecture

The diagram at the top shows one Django application with two entrances:

- **The management API** is for people. It uses JWTs, and it's where applications, access, and keys are set up.
- **The gateway** is for client applications. It uses API keys and runs an API only after every check passes.

Each Django app has one responsibility:

```text
apiforge/
├── config/              Settings, main URLs, error format, health check
├── apps/
│   ├── developers/      Accounts, JWT login, roles, login throttling
│   ├── applications/    Applications and ownership checks
│   ├── api_registry/    Registered APIs, handlers, sample catalog
│   ├── api_access/      Access requests, approval, revocation
│   ├── api_keys/        Key generation, hashing, validation
│   ├── gateway/         Gateway checks and rate limiting
│   └── analytics/       Usage logs and reports
├── docs/                Architecture, gateway, and database diagrams
├── tests/               Tests for the main features
├── .env.example
├── manage.py
└── requirements.txt
```

Within an app, `views.py` handles HTTP, `serializers.py` validates input, and most business rules are in `services.py`.

### From registration to first call

| Step | Who | Action | Result |
|---|---|---|---|
| 1 | Developer | Registers and logs in | Receives a JWT |
| 2 | Developer | Creates an application | Application is `active`, with default limits |
| 3 | Developer | Requests access to an API | Access is `pending` |
| 4 | Administrator | Approves the request | Access is `approved` |
| 5 | Developer | Generates an API key | The full key is shown once |
| 6 | Client application | Calls the gateway with the key | Receives the API's data |

A pending request can also be `rejected`, and approved access can be `revoked`. In both cases the developer can request access again.

### API keys

**Generation.** A key is `sk_live_` followed by 32 random bytes from Python's `secrets` module. An application needs at least one approved API before it can have a key.

**Storage.** Only an HMAC-SHA256 hash of the key is stored, along with its first 16 characters so people can recognise it. The full key appears once, when it's generated or regenerated, and can't be recovered later.

**Validation.** The gateway hashes the key it receives and looks for the same hash. The key must not be revoked or expired, and its application and owner must be active.

| Action | Effect |
|---|---|
| Revoke | The key stops working permanently |
| Regenerate | A new key replaces the old one, which stops working immediately |
| Expire | The key stops working at `expires_at`. Regenerating it requires a new date |
| Deactivate the application | All its keys are permanently revoked |

### Gateway request flow

![Gateway request flow](docs/gateway-flow.svg)

The gateway finds an API by its slug and runs a function from a fixed list in `apps/api_registry/handlers.py`. It never forwards a request to a URL, so it can't be used as an open proxy.

**To add an API:**

1. Write a function that returns its data and add it to `HANDLER_MAP`.
2. Register it with `POST /apis`, using the same `handler_key`.

An API registered without a matching function returns `404 handler_not_found`.

### Rate limiting

Each application can make **100 requests per minute** and **1,000 per hour** by default. Its keys share these limits, and administrators can change them.

APIForge uses the **fixed window** method: it counts requests in each clock minute and each clock hour. For every request, in one database transaction, it:

1. Finds the counters for the current minute and hour, and locks those rows.
2. Returns `429` if either limit has been reached.
3. Otherwise, adds one to both counters.

The lock is what makes this safe. Without it, two requests could both read `99`, and both be allowed as request number 100. With it, the second request waits until the first has finished counting.

Requests rejected by an earlier check, or by the limit itself, aren't counted.

**Trade-offs of this design:**

- **Bursts between windows.** An application could send 100 requests at 10:00:59 and 100 more at 10:01:00. The hourly limit still applies. A sliding window would smooth this out.
- **Database load.** Each allowed request updates two rows, and requests from one application wait for each other. Redis would suit much higher traffic.
- **Old counters stay.** Nothing deletes counters from past windows yet.

### Usage tracking and analytics

The gateway records every request, allowed or rejected: application, API, key ID, method, path, status, duration, and error code. It never records API keys, headers, or request bodies.

Reports cover the last 7 days unless you set `start` and `end`. Developers see only their own applications, and administrators see everything. Requests without a valid key can't be linked to an application, so only administrators see them.

### Database

![Database diagram](docs/database-er.svg)

| Relationship | Meaning |
|---|---|
| Developer → Application | A developer can own many applications |
| Application ↔ Registered API | Many-to-many through `ApplicationAPIAccess`, which stores the approval status |
| Application → API key | An application can have many keys |
| Application → Rate limit | An application has one set of limits |
| Application → Request counter | One counter for each minute or hour with requests |
| Application, API, API key → Usage log | Logs are kept, with an empty link, if any of these is deleted |
| Customer → Order | Sample data returned by the gateway |

Unique constraints prevent duplicate application names for one owner, duplicate access records, duplicate key hashes, and duplicate counters. Usage logs are indexed by application and date, and by API and date, for the reports.

## API reference

All paths start with `/api/v1`. Swagger UI at `/api/v1/docs` lists every field.

### Endpoints

**Access** shows who can call each endpoint. *Owner* means the application's owner or any administrator.

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/health` | Public | Check the server and database |
| POST | `/auth/register` | Public | Create a developer account |
| POST | `/auth/login` | Public | Get a JWT pair |
| POST | `/auth/refresh` | Public | Get a new access token |
| POST | `/auth/logout` | Public | Cancel a refresh token |
| GET | `/auth/profile` | Logged in | Show your account |
| GET | `/applications` | Logged in | List your applications |
| POST | `/applications` | Logged in | Create an application |
| GET | `/applications/{id}` | Owner | Show an application |
| PUT | `/applications/{id}` | Owner | Update an application |
| DELETE | `/applications/{id}` | Owner | Deactivate it and revoke its keys |
| GET | `/apis` | Logged in | List registered APIs |
| GET | `/apis/{id}` | Logged in | Show a registered API |
| POST | `/apis` | Admin | Register an API |
| PUT | `/apis/{id}` | Admin | Update a registered API |
| POST | `/applications/{id}/access-requests` | Owner | Request access to an API |
| GET | `/applications/{id}/permissions` | Owner | List the application's access records |
| GET | `/access-requests` | Admin | List pending requests |
| POST | `/access-requests/{id}/approve` | Admin | Approve a request |
| POST | `/access-requests/{id}/reject` | Admin | Reject a request |
| POST | `/applications/{id}/permissions/{api_id}/revoke` | Admin | Revoke approved access |
| GET | `/applications/{id}/keys` | Owner | List keys, without their values |
| POST | `/applications/{id}/keys` | Owner | Generate a key |
| DELETE | `/keys/{id}` | Owner | Revoke a key |
| POST | `/keys/{id}/regenerate` | Owner | Replace a key |
| GET | `/applications/{id}/rate-limit` | Owner | Show request limits |
| PUT | `/applications/{id}/rate-limit` | Admin | Change request limits |
| GET | `/gateway/products` | API key | Products data |
| GET | `/gateway/customers` | API key | Customers data |
| GET | `/gateway/orders` | API key | Orders data |
| GET | `/analytics/overview` | Logged in | Usage across your applications |
| GET | `/analytics/applications/{id}` | Owner | Usage for one application |
| GET | `/analytics/apis/{id}` | Admin | Usage for one API |

### Examples

These responses come from the running application. Tokens are shortened, and long lists are cut with `...`.

<details>
<summary><b>Register and log in</b></summary>

```http
POST /api/v1/auth/register
Content-Type: application/json

{"email": "dev@example.com", "password": "StrongPass123!", "full_name": "Example Developer"}
```

`201 Created`

```json
{
  "id": 2,
  "email": "dev@example.com",
  "full_name": "Example Developer",
  "role": "viewer",
  "is_active": true,
  "date_joined": "2026-12-28T12:17:45.211087Z"
}
```

New accounts always get the `viewer` role. Sending a `role` returns `400`.

```http
POST /api/v1/auth/login
Content-Type: application/json

{"email": "dev@example.com", "password": "StrongPass123!"}
```

`200 OK`

```json
{
  "access": "eyJhbGciOi...",
  "refresh": "eyJhbGciOi...",
  "token_type": "Bearer",
  "user": {
    "id": 2,
    "email": "dev@example.com",
    "full_name": "Example Developer",
    "role": "viewer",
    "is_active": true,
    "date_joined": "2026-12-28T12:17:45.211087Z"
  }
}
```

Send the access token with every management request:

```http
GET /api/v1/auth/profile
Authorization: Bearer eyJhbGciOi...
```

When it expires, send `{"refresh": "eyJhbGciOi..."}` to `/api/v1/auth/refresh` to receive a new `access` token. Send the same body to `/api/v1/auth/logout` to log out.

</details>

<details>
<summary><b>Create an application</b></summary>

```http
POST /api/v1/applications
Authorization: Bearer <developer token>
Content-Type: application/json

{"name": "Shopping Mobile App", "description": "Mobile client for catalog APIs"}
```

`201 Created`

```json
{
  "id": 1,
  "name": "Shopping Mobile App",
  "description": "Mobile client for catalog APIs",
  "status": "active",
  "owner_id": 2,
  "owner_email": "dev@example.com",
  "created_at": "2026-12-28T12:17:48.172976Z",
  "updated_at": "2026-12-28T12:17:48.172976Z"
}
```

`PUT` requires `name`. If `description` is left out, it's cleared.

</details>

<details>
<summary><b>Register an API (administrator)</b></summary>

```http
POST /api/v1/apis
Authorization: Bearer <admin token>
Content-Type: application/json

{
  "name": "Invoices API",
  "slug": "invoices",
  "endpoint_path": "/api/v1/gateway/invoices",
  "http_method": "GET",
  "handler_key": "invoices"
}
```

`201 Created`

```json
{
  "id": 4,
  "name": "Invoices API",
  "slug": "invoices",
  "description": "",
  "endpoint_path": "/api/v1/gateway/invoices",
  "http_method": "GET",
  "handler_key": "invoices",
  "is_active": true,
  "created_at": "2026-12-28T12:17:48.211048Z",
  "updated_at": "2026-12-28T12:17:48.211048Z"
}
```

</details>

<details>
<summary><b>Request and approve access</b></summary>

```http
POST /api/v1/applications/1/access-requests
Authorization: Bearer <developer token>
Content-Type: application/json

{"api_id": 1}
```

`201 Created`, with `"status": "pending"`. An administrator then approves it:

```http
POST /api/v1/access-requests/1/approve
Authorization: Bearer <admin token>
```

`200 OK`

```json
{
  "id": 1,
  "application_id": 1,
  "application_name": "Shopping Mobile App",
  "api_id": 1,
  "api_name": "Products API",
  "api_slug": "products",
  "status": "approved",
  "requested_at": "2026-12-28T12:17:48.236442Z",
  "reviewed_at": "2026-12-28T12:17:48.260656Z",
  "reviewed_by_email": "admin@example.com"
}
```

</details>

<details>
<summary><b>Generate, regenerate, and revoke an API key</b></summary>

```http
POST /api/v1/applications/1/keys
Authorization: Bearer <developer token>
Content-Type: application/json

{"name": "Primary key", "expires_at": "2027-12-31T23:59:59Z"}
```

`201 Created`. `expires_at` is optional. **Save `api_key` now, because it's never shown again.**

```json
{
  "id": 1,
  "application_id": 1,
  "name": "Primary key",
  "key_prefix": "sk_live_EXAMPLE0",
  "expires_at": "2027-12-31T23:59:59Z",
  "revoked_at": null,
  "last_used_at": null,
  "created_at": "2026-12-28T12:17:48.302062Z",
  "is_active": true,
  "api_key": "sk_live_EXAMPLE0..."
}
```

`GET /api/v1/applications/1/keys` returns the same fields without `api_key`.

`POST /api/v1/keys/1/regenerate` returns a new `api_key`. Send `{}` to keep the current expiry, a new `expires_at` to change it, or `null` to remove it.

`DELETE /api/v1/keys/1` revokes the key and returns it with `revoked_at` set and `"is_active": false`.

</details>

<details>
<summary><b>Call the gateway</b></summary>

```http
GET /api/v1/gateway/products
X-API-Key: <api key>
```

`200 OK`

```http
X-RateLimit-Limit-Minute: 100
X-RateLimit-Remaining-Minute: 99
X-RateLimit-Limit-Hour: 1000
X-RateLimit-Remaining-Hour: 999
```

```json
{
  "api": "products",
  "application_id": 1,
  "data": [
    {"id": 1, "sku": "SKU-1001", "name": "Wireless Mouse", "price": "799.00", "is_active": true},
    ...
  ]
}
```

</details>

<details>
<summary><b>Change and exceed a rate limit</b></summary>

```http
PUT /api/v1/applications/1/rate-limit
Authorization: Bearer <admin token>
Content-Type: application/json

{"requests_per_minute": 2, "requests_per_hour": 50, "is_enabled": true}
```

`200 OK`

```json
{
  "application_id": 1,
  "requests_per_minute": 2,
  "requests_per_hour": 50,
  "is_enabled": true,
  "updated_at": "2026-12-28T12:17:48.416960Z"
}
```

The third gateway request in the same minute returns `429 Too Many Requests`:

```http
Retry-After: 12
X-RateLimit-Limit-Minute: 2
X-RateLimit-Remaining-Minute: 0
X-RateLimit-Limit-Hour: 50
X-RateLimit-Remaining-Hour: 48
```

```json
{"error": {"code": "rate_limit_exceeded", "message": "Request limit exceeded."}}
```

`Retry-After` is the number of seconds to wait.

</details>

<details>
<summary><b>View analytics</b></summary>

```http
GET /api/v1/analytics/overview?start=2026-12-01T00:00:00Z&end=2026-12-31T23:59:59Z
Authorization: Bearer <developer token>
```

`200 OK`

```json
{
  "start": "2026-12-01T00:00:00Z",
  "end": "2026-12-31T23:59:59Z",
  "total_requests": 7,
  "successful_requests": 2,
  "failed_requests": 5,
  "requests_per_api": [
    {"api_id": 1, "slug": "products", "name": "Products API", "request_count": 4},
    ...
  ],
  "requests_per_application": [
    {"application_id": 1, "name": "Shopping Mobile App", "request_count": 7}
  ],
  "usage_over_time": [
    {"day": "2026-12-28", "request_count": 7}
  ],
  "most_used_apis": [
    {"api_id": 1, "slug": "products", "name": "Products API", "request_count": 4},
    ...
  ]
}
```

The application and API reports use the same format, and add `application_id` and `application_name`, or `api_id` and `api_slug`.

</details>

### Errors

Every API error has the same structure. Use `code` in programs and `message` for people.

```json
{"error": {"code": "access_denied", "message": "This application does not have access to the requested API."}}
```

Invalid input also includes `details` for each field:

```json
{
  "error": {
    "code": "validation_error",
    "message": "The request could not be processed.",
    "details": {"name": ["You already have an application with this name."]}
  }
}
```

**Gateway errors**

| Status | Code | Meaning |
|---|---|---|
| 401 | `missing_api_key` | No `X-API-Key` header |
| 401 | `invalid_api_key` | Unknown key, or one that has been replaced |
| 401 | `api_key_revoked`, `api_key_expired` | The key no longer works |
| 403 | `application_inactive`, `owner_inactive` | The application or its owner is disabled |
| 403 | `api_inactive` | The API is turned off |
| 403 | `access_denied` | The application isn't approved for this API |
| 404 | `unknown_gateway_route` | No API has this slug |
| 404 | `handler_not_found` | The API is registered but has no code |
| 405 | `method_not_allowed` | Wrong HTTP method |
| 429 | `rate_limit_exceeded` | Too many requests |
| 500 | `internal_error` | The API failed. Details are only in the server log |

**Management API errors**

| Status | Code | Meaning |
|---|---|---|
| 400 | `validation_error` | Invalid input |
| 400 | `approved_access_required` | A key needs at least one approved API |
| 400 | `expiration_required` | An expired key needs a new `expires_at` |
| 400 | `application_inactive` | Not possible for an inactive application |
| 400 | `access_request_pending`, `access_already_approved` | Access was already requested or approved |
| 400 | `access_request_not_pending`, `access_not_approved` | Access isn't in the right state for this action |
| 401 | `not_authenticated` | No JWT was sent |
| 401 | `token_not_valid` | The JWT is invalid or expired |
| 401 | `authentication_failed` | Wrong email or password |
| 401 | `api_key_revoked` | A revoked key can't be regenerated |
| 403 | `permission_denied` | Not the owner, or not an administrator |
| 404 | `not_found` | The record doesn't exist |
| 429 | `throttled` | Too many login attempts |

## Security

| Risk | Protection |
|---|---|
| Stolen database | Passwords are hashed by Django. API keys are stored only as HMAC hashes, and the HMAC secret is kept outside the database |
| Leaked API key | Keys can be revoked, replaced, or given an expiry date, and work only for approved APIs |
| Access to someone else's data | Every application and key endpoint checks the owner |
| Users making themselves administrators | Registration rejects a `role` field |
| Password guessing | 10 login attempts per minute for each IP address. `X-Forwarded-For` is ignored unless a proxy is configured |
| Weak passwords | Short, common, numeric, and email-like passwords are rejected |
| Open proxy | The gateway runs only built-in functions and never calls a URL |
| Too many requests | Limits stay correct when requests arrive at the same time |
| Secrets in logs | API keys, tokens, and passwords are never logged |
| Internal details in errors | Gateway failures return a general message |

**Why HMAC-SHA256 for keys, and not a slow password hash?** Slow hashes protect passwords because people choose guessable ones. An API key has 256 random bits, so it can't be guessed, and a fast hash lets the gateway find it with one indexed lookup.

**Before deploying,** set `DJANGO_DEBUG=False`, `DJANGO_HTTPS_ONLY=True`, and `DJANGO_ALLOWED_HOSTS`. If you use a reverse proxy, set `TRUSTED_PROXY_COUNT`. If it also handles HTTPS, configure Django's `SECURE_PROXY_SSL_HEADER`, or the HTTPS redirect will loop. Then run `python manage.py check --deploy`.

## Limitations and next steps

APIForge is a portfolio project that runs locally. Known limits:

- **Logout cancels only the refresh token.** An access token already issued keeps working until it expires, up to 30 minutes.
- **Login throttling is per process.** Counts are held in memory, so a shared cache is needed when running several servers. Registration and the `/admin/` login aren't throttled.
- **No pagination.** List endpoints return every record.
- **Usage logs are written during the request.** A background queue would make the gateway faster.
- **No cleanup.** Old counters and usage logs are never deleted.
- **Handlers are read-only.** The three sample APIs support only `GET`.

Possible next steps are Redis counters with a sliding window, separate limits for each API, alerts for unusual usage, and automated tests on every push.
