# APIForge v2 Plan

This is the working plan for rebuilding APIForge as a shared API gateway with a dashboard. We build one sub-phase at a time, and each sub-phase is one small commit.

## 1. Problem statement

Companies that share their APIs with customers and partners have to build the same things again and again: API keys, access control, rate limits and monitoring. Doing this separately in every service takes time, causes mistakes, and makes it hard to see who is calling what.

**APIForge solves this with one gateway and one dashboard.** A company connects its APIs once. APIForge then issues keys to that company's customers, checks every request, and records what happened. New endpoints are picked up automatically, so nobody has to add them by hand.

This is a learning project. It is built to show how a real API gateway works.

## 2. Words we use

| Word | Meaning | Example |
|---|---|---|
| Client app | A company that connects its APIs to APIForge | ShopEasy |
| Service | One group of that company's APIs | Products, Orders |
| Endpoint | One API call | `GET /products/{id}` |
| Consumer | A customer of that company who calls its APIs | A partner store |
| API key | The secret a consumer sends with each request | `sk_live_...` |

The URL decides **where** a request goes. The API key decides **who** is calling.

```http
GET /gateway/shopeasy/products/12
X-API-Key: sk_live_...
```

## 3. Roles

| Role | What they can do |
|---|---|
| Super admin | Register and disable client apps, create app admins, see all logs |
| App admin | Manage their own app's services, consumers, keys and limits, and see their own logs |
| Viewer | Read-only access to their own app's dashboard |

Everyone uses the same login page and dashboard. The menu depends on the role. There is no public sign-up: the super admin creates app admins, and app admins create viewers.

```mermaid
flowchart LR
    SA[Super admin] --> P[All client apps]
    SA --> U[Create app admins]
    AA[App admin] --> O[Own client app]
    O --> S[Services and endpoints]
    O --> C[Consumers and keys]
    O --> L[Limits and logs]
    V[Viewer] -->|read only| O
```

## 4. Architecture

```mermaid
flowchart TB
    D[Dashboard: HTML, CSS, JS] -->|JWT| M[Management API]
    C[Consumer or test console] -->|API key| G[Gateway]
    M --> DB[(PostgreSQL)]
    G --> DB
    G --> A1[ShopEasy]
    G --> A2[MediCare]
    G --> A3[LearnHub]
    G -.->|optional later| X[External API]
```

Everything runs in one Django project. Django also serves the dashboard, so no CORS setup is needed.

### How we reuse the existing code

We edit this repo step by step. Existing folder names stay, because renaming Django apps breaks their migrations.

| Folder | Today | In v2 |
|---|---|---|
| `apps/developers` | Developer accounts | Users and roles |
| `apps/client_apps` | Does not exist | Client apps, services, endpoints, discovery |
| `apps/applications` | Developer applications | Consumers |
| `apps/api_access` | Approval workflow | Which services a consumer can use |
| `apps/api_keys` | API keys | Consumer API keys |
| `apps/gateway` | Gateway and limits | Gateway with path routing, limits and quotas |
| `apps/analytics` | Usage analytics | Request, process and audit logs |
| `apps/api_registry` | Built-in sample APIs | Removed once the new gateway works |
| `demo_apps/` | Does not exist | The three demo apps |
| `dashboard/` | Does not exist | HTML, CSS and JS |

The old features keep working through Phase 3. From Phase 4 they are replaced piece by piece, so the old gateway is unavailable until Phase 5 is done. Existing local data is only test data, and Phase 9 adds fresh demo data.

## 5. Data model

```mermaid
erDiagram
    CLIENT_APP ||--o{ USER : "has admins"
    CLIENT_APP ||--o{ SERVICE : has
    SERVICE ||--o{ ENDPOINT : has
    CLIENT_APP ||--o{ CONSUMER : has
    CONSUMER ||--o{ API_KEY : owns
    CONSUMER ||--o{ SERVICE_ACCESS : has
    SERVICE ||--o{ SERVICE_ACCESS : allows
    PLAN ||--o{ CONSUMER : "applies to"
    SERVICE ||--o| RATE_LIMIT : "is limited by"
    CLIENT_APP ||--o{ REQUEST_LOG : records
    REQUEST_LOG ||--o{ PROCESS_STEP : has
    USER ||--o{ AUDIT_LOG : performs
```

| Model | Main fields |
|---|---|
| User | email, full_name, role, client_app |
| ClientApp | name, slug, target, openapi_url, is_active |
| Service | client_app, name, prefix, is_active |
| Endpoint | service, method, path, source (imported, learned, manual) |
| Consumer | client_app, name, email, plan, is_active |
| ServiceAccess | consumer, service |
| APIKey | consumer, name, key_prefix, key_hash, expires_at, revoked_at |
| RateLimit | service, requests_per_minute |
| Plan | client_app, name, requests_per_minute, monthly_quota |
| RequestLog | request_id, client_app, consumer, endpoint, end_user, method, path, status, duration_ms, response_preview |
| ProcessStep | request_log, step, result, detail |
| AuditLog | user, client_app, action, target, created_at |

## 6. Connecting a client app

What a client app provides:

| Field | Required | Purpose |
|---|---|---|
| Name and slug | Yes | The slug becomes `/gateway/<slug>/` |
| Target | Yes | Which demo app handles requests, or a base URL later |
| OpenAPI URL | No | Lets APIForge import all endpoints |
| Admin email | Yes | The first app admin |
| Shared secret | External apps only | Proves the request came through the gateway |
| `X-End-User` header | No | Names the person behind a request. The consumer supplies it, so it is shown as unverified |

```mermaid
sequenceDiagram
    participant SA as Super admin
    participant F as APIForge
    participant App as Client app
    participant AA as App admin
    SA->>F: Register app with slug and target
    F->>App: Read OpenAPI file
    F->>F: Create services and endpoints
    F->>AA: Create app admin account
    AA->>F: Add consumer and allowed services
    AA->>F: Generate API key
    F-->>AA: Show key once
```

## 7. Finding endpoints automatically

The gateway forwards every path under `/gateway/<slug>/`, so a new endpoint works straight away.

```mermaid
flowchart TD
    R[Request arrives] --> M{Known endpoint?}
    M -->|Yes| U[Use it]
    M -->|No| N["Replace IDs with {id}"]
    N --> F[Forward request]
    F --> C{404 or too many learned endpoints?}
    C -->|Yes| I[Do not save]
    C -->|No| S[Save as learned endpoint]
    O[OpenAPI import or Sync] --> S2[Save as imported endpoints]
    H[Manual form] --> S3[Save as manual endpoint]
```

- **Import:** read the OpenAPI file. The first part of the path becomes the service, so `/orders/5` belongs to `orders`.
- **Sync:** import again to add new endpoints and mark removed ones.
- **Learn:** `/products/12` and `/products/40` are both saved as `/products/{id}`.
- **Safety:** 404 responses are ignored, and each app can learn at most 200 endpoints.

## 8. Gateway flow

```mermaid
flowchart TD
    A[Request] --> B{Client app active?}
    B -->|No| E1[404 or 403]
    B -->|Yes| C{Key valid for this app?}
    C -->|No| E2[401]
    C -->|Yes| D{Consumer allowed to use service?}
    D -->|No| E3[403]
    D -->|Yes| E{Under limit and quota?}
    E -->|No| E4[429]
    E -->|Yes| F[Forward to target]
    F --> L[Save request log and steps]
    E1 --> L
    E2 --> L
    E3 --> L
    E4 --> L
    L --> R[Return response]
```

For demo apps, the gateway finds the matching view in that app's `urls.py` and calls it directly. Demo apps have no public URL of their own.

## 9. API key lifecycle

```mermaid
stateDiagram-v2
    [*] --> Active: Generate
    Active --> Active: Regenerate
    Active --> Expired: Expiry date passes
    Active --> Revoked: Revoke
    Expired --> Active: Regenerate with a new date
    Revoked --> [*]
```

Keys are random, shown once, and stored only as a hash.

## 10. Logs

| Log | Answers | Example |
|---|---|---|
| Request log | Who called what, and what came back | Consumer A, `GET /orders/{id}`, 200, 45 ms |
| Process log | What the gateway did at each step | Key valid, access allowed, limit 8/10, forwarded |
| Audit log | Who changed a setting | App admin disabled the Orders service |

Response previews are cut to 1,000 characters. Fields such as `password`, `token` and `api_key` are masked. Raw keys and auth headers are never stored.

## 11. Demo apps

| Client app | Service | Endpoints |
|---|---|---|
| ShopEasy | products | list, get, create, update |
| | orders | list, get, create, cancel |
| | customers | list, get, create |
| MediCare | doctors | list, get, availability |
| | appointments | list, get, book, cancel |
| LearnHub | courses | list, get, create |
| | students | list, get, create |
| | enrollments | list, enroll, progress, drop |

Demo data lives in simple Python lists and resets when the server restarts.

## 12. Dashboard pages

- Login
- Overview with totals and charts
- Client apps and app admins (super admin)
- Services and endpoints, with Sync
- Consumers, access and keys
- Plans and limits
- Request logs with filters and a detail view
- Audit logs
- Test console for sending a request and seeing each step

## 13. Phases

Work on one sub-phase, check it, commit it, then move on.

### Phase 0: Plan and cleanup
- [x] 0.1 Add this plan and update the README
- [x] 0.2 Simplify shared error handling and account code
- [x] 0.3 Remove unused code and trim the old test suite to the main cases

### Phase 1: Accounts and roles
- [x] 1.1 Add super admin, app admin and viewer roles
- [x] 1.2 Add permission checks for each role
- [x] 1.3 Add logout with token blacklisting
- [x] 1.4 Turn off public sign-up and add a command to create the super admin

### Phase 2: Demo apps
- [x] 2.1 Add a shared helper for demo data and responses
- [x] 2.2 ShopEasy products and customers
- [x] 2.3 ShopEasy orders
- [x] 2.4 MediCare doctors and appointments
- [x] 2.5 LearnHub courses, students and enrollments
- [x] 2.6 OpenAPI file for each demo app

### Phase 3: Client apps and endpoints
- [x] 3.1 ClientApp model and migration
- [x] 3.2 API to create, list, edit and disable client apps
- [x] 3.3 Link users to a client app
- [x] 3.4 API to create app admins and viewers
- [x] 3.5 Service and Endpoint models
- [x] 3.6 API to manage services and endpoints by hand
- [x] 3.7 Import endpoints from OpenAPI
- [x] 3.8 Sync endpoints after changes

### Phase 4: Consumers and keys
- [x] 4.1 Turn applications into consumers of a client app
- [x] 4.2 API to manage consumers
- [x] 4.3 Replace the approval workflow with service access
- [x] 4.4 Link API keys to consumers
- [x] 4.5 Update key generation, revocation and regeneration

### Phase 5: Gateway
- [x] 5.1 Route `/gateway/<slug>/<path>`
- [x] 5.2 Check the key belongs to that client app
- [x] 5.3 Check service access
- [x] 5.4 Forward requests to demo apps
- [x] 5.5 Learn unknown endpoints from traffic
- [x] 5.6 Remove the old gateway and `api_registry`

### Phase 6: Limits and quotas
- [x] 6.1 Plans with per-minute limits
- [x] 6.2 Per-service limits
- [x] 6.3 Monthly quotas
- [x] 6.4 API to manage plans and limits

### Phase 7: Logs and analytics
- [x] 7.1 Extend request logs with request ID, endpoint and end user
- [x] 7.2 Store a masked response preview
- [x] 7.3 Record process steps
- [x] 7.4 API to list, filter and view request logs
- [x] 7.5 Record and list audit logs
- [x] 7.6 Summary numbers for the dashboard

### Phase 8: Dashboard
- [x] 8.1 Base layout, styles and API helper
- [x] 8.2 Login page and role-based menu
- [ ] 8.3 Client apps page
- [ ] 8.4 Users page
- [ ] 8.5 Services and endpoints page
- [ ] 8.6 Consumers and keys page
- [ ] 8.7 Plans and limits page
- [ ] 8.8 Request logs and detail view
- [ ] 8.9 Audit logs page
- [ ] 8.10 Overview charts
- [ ] 8.11 Test console

### Phase 9: Finish
- [ ] 9.1 Command to seed demo data
- [ ] 9.2 A few tests for roles, data separation, keys, routing and limits
- [ ] 9.3 Refresh the SVG diagrams
- [ ] 9.4 Rewrite the README for v2

### Later, if wanted
- Alerts at 80% of quota or on error spikes
- Key replacement with a short overlap
- IP allowlist per key
- Service health checks
- CSV export
- Forwarding to external URLs, limited to addresses the super admin approves

## 14. Working rules

- One sub-phase per commit. Wait for approval before the next one.
- Use plain functions and simple classes. Give each file one job.
- Write short comments that explain why.
- Avoid extra layers. Keep only essential database rules, such as unique emails.
- Every query for an app admin or viewer is filtered by their client app.
- Keep tests few and focused on important rules.
- Tick off each sub-phase here when it is done.
