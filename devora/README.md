# DEVORA – Intelligent Resource & Asset Management System

**DEVORA** is an intelligent resource and asset management platform. This
repository contains a complete, modular **backend** (no frontend) for managing
physical assets such as:

- Computers and laptops
- Projectors
- Routers
- Laboratory equipment
- Office equipment

The system supports asset registration, tracking, categories, locations,
allocation, return, maintenance, condition, availability, full asset history,
and dashboard statistics. The architecture is layered and ready to be expanded
(analytics, intelligent insights, notifications, inventory, reporting, …).

---

## 1. Project overview

DEVORA exposes a versioned REST API under `/api/v1`, backed by PostgreSQL via
SQLAlchemy 2.x, with request/response validation through Pydantic v2, database
migrations through Alembic, and an ASGI server (Uvicorn) running FastAPI.

Core principles:

- **Clean modular architecture** – routes → services → repositories → models;
  schemas are separate from ORM models.
- **Correct relationships & constraints** – primary keys, foreign keys, unique
  identifiers, timestamps; duplicate asset identifiers are rejected.
- **Auditable history** – registration, information updates, condition changes,
  allocation, return, and maintenance events are recorded per asset.
- **Safe schema management** – tables are only created/altered through Alembic
  migrations; the application never silently creates, recreates, or drops
  tables at startup.
- **No hard-coded secrets** – all credentials come from environment variables;
  see `.env.example`.

---

## 2. Features

### Asset Management
Register new assets; list all assets; retrieve details; update information;
delete assets. Track **condition** (e.g. `good`, `damaged`, `repaired`, …) and
**availability** status: `available`, `allocated`, `under_maintenance`,
`retired`. Unique `asset_tag` identifier per asset; generated automatically when
omitted. Optional `category_id` and `location_id`. 

### Category Management
Create / list / retrieve / update categories; delete a category **when safe**
(i.e. when no assets reference it). Examples: *Computer*, *Networking*,
*Laboratory Equipment*.

### Location Management
Register locations or departments; list; retrieve; update. Assign assets to
locations; view assets by location (`GET /api/v1/locations/{id}/assets`).

### Asset Allocation
Assign an asset to a **person** or **department**; record `allocation_date`;
record `return_date`; track `status` (`active` / `returned`); allocation date;
return workflow (`POST /api/v1/allocations/{id}/return`); **reject assigning
an unavailable asset** (`409 Conflict` unless `status == "available"`); prevent
double allocation.

### Maintenance Management
Create maintenance records; update repair status; store descriptions; store
maintenance dates and costs; per-asset maintenance history. Status values:
`scheduled`, `in_progress`, `completed`, `cancelled`. Open maintenance marks an
available asset `under_maintenance`; closing the last open record returns it to
`available`. 

### Asset History
Chronological per-asset audit trail. Event types:

| event_type           | when recorded                                   |
|----------------------|-------------------------------------------------|
| `registration`       | asset created                                   |
| `information_update` | asset fields changed                            |
| `condition_change`   | `condition` changed (old/new recorded)          |
| `allocation`         | asset checked out                               |
| `return`             | asset checked in                                |
| `maintenance`        | maintenance created / updated                   |

### Dashboard Statistics
`GET /api/v1/dashboard/stats` returns:

```json
{
  "total_assets": 12,
  "available_assets": 7,
  "allocated_assets": 3,
  "under_maintenance_assets": 2,
  "assets_by_category": {"Computer": 5, "Networking": 4, "Uncategorized": 3},
  "assets_by_condition": {"good": 9, "damaged": 3}
}
```

### Authentication & Authorization
**JWT Bearer authentication** with two roles: `admin`, `user`.

- `POST /api/v1/auth/register` – open registration; creates a `user`; full name
  (≤100 chars), valid email (≤150 chars), password (8–72 UTF-8 bytes); passwords
  are hashed with **bcrypt**; plaintext passwords are never stored.
- `POST /api/v1/auth/login` – verify email + password; returns
  `{access_token, token_type, expires_in}`; `token_type` is `bearer`.
- `GET /api/v1/auth/me` – current user.
- **JWT:** HS256, signed with `JWT_SECRET_KEY`; access-token lifetime is
  `ACCESS_TOKEN_EXPIRE_MINUTES`, in minutes (default `60`); `sub` contains
  the user id; server re-checks user exists + `is_active` + current DB `role`.
- **Authorization:** everything requires authentication **except** health
  (`GET /health`, `GET /health/ready`), `POST /api/v1/auth/register`,
  `POST /api/v1/auth/login`. `/`, `/docs`, `/redoc`, `/openapi.json`, all
  `/api/v1/*` business endpoints, and admin endpoints require Bearer auth;
  unknown/inactive user, missing/invalid/expired token → `401` +
  `WWW-Authenticate: Bearer`; insufficient role → `403`.
- **Admin-only:** `PATCH /api/v1/users/{user_id}/role`, body `{"role":
  "admin"}` or `{"role": "user"}`; sets `users.role`; `404` if user missing;
  `422` for invalid role. Regular `user` cannot call it.
- **Bootstrap first admin:** see **First admin bootstrap** below; register
  normally (`role='user'`), then an operator promotes exactly one intended
  account. Subsequent promotions can use
  `PATCH /api/v1/users/{user_id}/role` as an `admin`.
- `users` table (**created by migration only if absent; never dropped**):
  `id`, `full_name`, `email`, `password_hash`, `is_active`, `created_at`,
  `updated_at`, **`role`**. Added `role`: `VARCHAR(50) NOT NULL DEFAULT 'user'`;
  `CHECK (role IN ('admin','user'))`. Existing `users_pkey`, `users_email_key`
  unique index/constraint on `id` / `email` are reused. Existing users keep
  all data and receive `role='user'`. No other `users` columns are altered;
  `allocated_to` remains a string; `email` matching remains case-sensitive.
- **API request protection:** `Authorization: Bearer <access_token>`.
  Send `Content-Type: application/json`. No cookies/CSRF; no refresh tokens;
  password reset, email verification, MFA, session revocation, per-user
  rate-limiting are not implemented unless added explicitly.

### API quality
Proper HTTP status codes (`201`, `200`, `204`, `400`, `401`, `403`, `404`,
`409`, `422`, `503`…), Pydantic validation of all incoming data, explicit
response schemas, `404` for missing resources, `409` for conflicts (duplicates,
unavailable asset, unsafe category deletion, …), `401` for unauthenticated,
`403` for forbidden, `422` for request validation (sensitive input is not
echoed in validation errors), consistent `{"detail", "error"}` error bodies,
OpenAPI docs (Bearer-protected in this configuration).

---

## 3. Object-Oriented Programming demonstration (required)

### Run

```bash
python -m app.oop_demo.demo
```

*(from inside the `devora` project folder; **no PostgreSQL and no FastAPI
server are required**)*

### The `Asset` class

`app/oop_demo/asset_oop.py` defines:

```python
class Asset:
    def __init__(self, name, condition="good", asset_id=None): ...

    name        # PUBLIC attribute
    _condition  # PROTECTED attribute (single underscore, convention)
    __asset_id  # PRIVATE-like attribute (double underscore, name mangling)

    def display_info(self): ...          # show asset information
    def update_condition(self, new): ... # update condition
    def get_asset_id(self): ...          # public accessor for private id
```

### Class, Object, and Access Modifiers

- **Class** – `Asset`, a reusable blueprint.
- **Object** – instances such as `computer = Asset("Computer")`,
  `projector = Asset("Projector")`, `router = Asset("Router")`. The demo
  creates **multiple independent objects**; mutating one never affects the
  others (`computer.name = "X"` does not change `projector.name`, etc.).
- **Public** – `name`: readable/writable from anywhere.
- **Protected** – `_condition`: *by convention* "internal use; subclasses may
  use it". **Python does not strictly enforce protected access.**
- **Private** – `__asset_id`: Python applies *name mangling*, renaming the
  attribute to `_Asset__asset_id`. Code *inside* the class uses
  `self.__asset_id`. **Python does not strictly enforce private access**; it
  only prevents accidental name collisions. Anyone can technically read
  `obj._Asset__asset_id`, but the supported way outside the class is
  `obj.get_asset_id()`. Accessing `obj.__asset_id` raises `AttributeError`
  because no attribute named `__asset_id` exists.
- **Name mangling demo** – prints `obj.__dict__`, shows
  `_Asset__asset_id`, tries `obj.__asset_id` (→ `AttributeError`), and reads
  `obj._Asset__asset_id` (works) to prove there is no Java-style `private`
  keyword enforcement.

> **Important:** Python access modifiers are *not* strictly enforced like
> Java/C++ `public` / `protected` / `private`. `_name` and `__name` are naming
> conventions; `__name` triggers name mangling inside a class body. Enforcement
> is by social contract (and testing), not by the interpreter blocking access.

### Future OOP architecture

- **Encapsulation** – `Asset` bundles data + methods; `_condition` is only
  meant to be changed through `update_condition()`; private id is exposed
  read-only via `get_asset_id()`. FastAPI services encapsulate business rules
  behind clean interfaces.
- **Inheritance** – `Asset` can serve as a base class:
  `class Computer(Asset): ...`, `class Projector(Asset): ...`,
  `class Router(Asset): ...`, adding type-specific attributes.
- **Polymorphism** – subclasses can override `display_info()` /
  `update_condition()`; callers can treat `Computer`, `Projector`, `Router`
  uniformly as `Asset`. Service/repository methods are written against shared
  abstractions.
- **Abstraction** – callers need not know how data is stored; routes depend on
  services, services on repositories, repositories on SQLAlchemy. An abstract
  base class / `Protocol` can formalize interfaces later.

*(These are intentionally **not** forced into the initial implementation; the
teaching class stays simple and the backend uses SQLAlchemy `Asset` records.)*

---

## 4. Technology stack

| Layer            | Technology                         |
|------------------|------------------------------------|
| Language         | Python 3.11+ (tested on 3.13)      |
| Web framework    | FastAPI                            |
| ASGI server      | Uvicorn                            |
| ORM              | SQLAlchemy 2.x                     |
| Validation       | Pydantic v2 (+ `email-validator`)  |
| Database         | PostgreSQL                         |
| PostgreSQL driver| Psycopg 3 (`psycopg[binary]`)      |
| Migrations       | Alembic                            |
| Authentication   | JWT (PyJWT, HS256) + bcrypt        |
| Testing          | pytest + FastAPI TestClient + httpx |
| Configuration    | environment variables / `.env`     |

---

## 5. Installation

```bash
cd devora

# create & activate a virtual environment
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### Environment setup

```bash
# Windows PowerShell
Copy-Item .env.example .env
# macOS / Linux
cp .env.example .env
```

Edit `.env` (or export environment variables). **Never commit real secrets.**
`.gitignore` excludes `.env`; `.env.example` contains only placeholders.

```dotenv
DATABASE_URL=postgresql+psycopg://devora:change_me@localhost:5432/devora

# OR, when DATABASE_URL is not set:
POSTGRES_USER=devora
POSTGRES_PASSWORD=change_me
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=devora

# Required. Generate a long random value; never commit the real key.
JWT_SECRET_KEY=replace_with_long_random_secret
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Optional comma-separated browser origins; omit for no CORS; never use `*`.
CORS_ORIGINS=
```

Generate a secure `JWT_SECRET_KEY`, e.g.:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

- `DATABASE_URL`, when set, overrides the individual `POSTGRES_*` variables.
- The connection string scheme is `postgresql+psycopg://` (Psycopg 3).
- Credentials are read **only** from the environment; nothing sensitive is
  hard-coded. `DATABASE_URL` should contain the correct user/password, host,
  port, database name, and any required SSL/query options for your deployment.
- `POSTGRES_DB` / URL database name must match PostgreSQL exactly. On PostgreSQL,
  unquoted `devora` and a database created as `"Devora"` are different names;
  this checkout's local database is `Devora`.
- `JWT_SECRET_KEY` has no committed default; the app refuses to start without
  it. `ACCESS_TOKEN_EXPIRE_MINUTES` must be an integer number of minutes.
---

## 6. PostgreSQL setup

Install PostgreSQL and start the server, then create a role and database, e.g.:

```sql
CREATE USER devora WITH PASSWORD 'change_me';
CREATE DATABASE devora OWNER devora;
```

(`change_me` is a placeholder; use a real secret only in your local `.env`,
never in committed files.)

Connectivity check:

```bash
psql -h localhost -U devora -d devora
```

---

## 7. Database migrations (Alembic)

Run from the `devora` project root **after** PostgreSQL is reachable and
`.env` / environment variables are set:

```bash
alembic upgrade head        # apply all migrations, create tables
alembic current             # show current revision
alembic history             # show revision history
alembic check               # (optional) verify model/migration sync
```

Creating a new migration during development:

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

Rolling back **explicitly** (only intentionally; inspect first!):

```bash
alembic downgrade -1
```

- Migration scripts live in `alembic/versions/`; initial revision
  `0001_initial_schema` creates `categories`, `locations`, `assets`,
  `allocations`, `maintenance_records`, `asset_history`.
- Revision `0002_users` **safely handles `users`**:
  - if `users` is absent, creates it with original columns + `role`;
  - if `users` already exists (e.g. created in pgAdmin), leaves it and all rows
    intact; creates no duplicate table;
  - adds `role VARCHAR(50) NOT NULL DEFAULT 'user'` only if missing; existing
    users receive `role='user'`; adds `CHECK (role IN ('admin','user'))` only
    if missing; refuses to add the check if invalid existing values are found;
  - reuses `users_pkey`, `users_email_key`, `users_id_seq`; `upgrade()` has no
    `DROP`, `TRUNCATE`, `DELETE`, `DROP COLUMN`, or `CREATE TABLE users` when
    it already exists; no other `users` column changes.
- **No tables are created/dropped/recreated automatically** by app startup;
  schema changes happen only when you run Alembic. `Base.metadata.create_all`
  is not called in production code. The `downgrade()` in migrations only runs
  if you explicitly invoke `alembic downgrade`.
- `0002_users` downgrade removes only the `role` check, not user data; it does
  not drop the `role` column. **Backup before migrating** (`pg_dump`) and verify
  `alembic check`, `users` row counts, and `users` constraints after upgrade.
- Schema target is taken from `DATABASE_URL` / `POSTGRES_*`, never from a
  committed secret.

---

## 8. Running the backend

```bash
uvicorn app.main:app --reload
```

- API base URL: `http://127.0.0.1:8000`
- API prefix: `/api/v1`
- **Interactive API documentation (Swagger UI): `http://127.0.0.1:8000/docs`**
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- Docs require Bearer auth; in Swagger, click **Authorize** and enter
  `<access_token>` (not `Bearer `; Swagger adds that prefix).
- Health: `GET /health` ; `GET /health/ready` ; root `GET /` (root requires
  Bearer; health is public).

Production-style run:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### CORS

CORS is **disabled by default**. Set `CORS_ORIGINS` to a comma-separated list
of explicit browser origins, e.g.
`CORS_ORIGINS=https://app.example.com,https://admin.example.com`. Scheme +
host + optional port must match; `*` is rejected. No cookie authentication is
used, so CORS credentials are disabled; browser clients send
`Authorization: Bearer <token>`. Allowed methods are `GET`, `POST`, `PUT`,
`PATCH`, `DELETE`, `OPTIONS`; allowed request headers are `Authorization` and
`Content-Type`; `WWW-Authenticate` is exposed. Same-origin clients and
server-to-server clients do not need CORS.

### Logging

Uvicorn access/error logging is used; DEVORA logs safe event type + request
path for `ValueError`, database, and unhandled application errors. FastAPI
`HTTPException` responses use consistent JSON. Clients receive sanitized error
bodies. **Do not log JWTs, passwords, password hashes, `JWT_SECRET_KEY`, database
URLs/passwords, SQL parameter values, or sensitive payloads.** Database error
details are not returned; unhandled error details are not returned. Render
collects stdout/stderr; production log retention, scrubbing, levels, request
IDs, and external error tracking must be configured in your deployment.

---

## First admin bootstrap (safe + verified)

There is **no automatic first-admin promotion**, no insecure `role` registration
field, and no committed admin password. Registered users always start as
`role='user'`, `is_active=true`.

1. Start PostgreSQL + DEVORA with `JWT_SECRET_KEY`, `DATABASE_URL` /
   `POSTGRES_*`, `ACCESS_TOKEN_EXPIRE_MINUTES`, and migration
   `alembic upgrade head` complete. Confirm revision `0002_users`.
2. Register your own account. Replace `you@example.com`, `First Admin`, and
   `change_me_long_enough`; use a **strong unique password**, never commit it.

   ```bash
   curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
     -H 'Content-Type: application/json' \
     -d '{"full_name":"First Admin","email":"you@example.com","password":"change_me_long_enough"}'
   ```

   Success is `201`. Response `role` must be `user`; response contains no
   password or `password_hash`. On Windows PowerShell use `curl.exe`, or use
   Swagger `POST /api/v1/auth/register`, or pgAdmin. `change_me_long_enough`
   is an illustrative request value, **not a real secret**.
3. Independently confirm exactly one matching account exists. Connect as a
   PostgreSQL operator, in **pgAdmin Query Tool**, `psql`, or Render's database
   query console; choose correct database (`Devora` locally; exact production
   name). Never inspect/paste `password_hash` into chat or logs.

   ```sql
   SELECT id, full_name, email, role, is_active
   FROM users
   WHERE email = 'you@example.com';
   ```

   **Stop** if result count is not exactly `1`; verify spelling and case
   (`users_email_key` is case-sensitive); do not promote `id` blindly. Keep
   `is_active` `true`. Only run next step when one intended row is returned.
4. Run this **safe transaction**. Replace `you@example.com`. `target_email`
   must match exactly. It checks `COUNT(*) = 1`, checks `ROW_COUNT = 1`, locks
   no other account, changes only `role` + `updated_at`, and raises/rolls back
   rather than promoting zero, multiple, or already-`admin` accounts. On any
   error, run `ROLLBACK` (then fix and restart); do not ignore error.

   ```sql
   BEGIN;

   DO $$
   DECLARE
       target_email CONSTANT text := 'you@example.com';
       matching_accounts integer;
       affected integer;
   BEGIN
       SELECT COUNT(*)
       INTO matching_accounts
       FROM users
       WHERE email = target_email;

       IF matching_accounts <> 1 THEN
           RAISE EXCEPTION
               'Expected exactly one account for %, found %; roll back',
               target_email, matching_accounts;
       END IF;

       UPDATE users
       SET role = 'admin',
           updated_at = CURRENT_TIMESTAMP
       WHERE email = target_email
         AND role <> 'admin';

       GET DIAGNOSTICS affected = ROW_COUNT;

       IF affected <> 1 THEN
           RAISE EXCEPTION
               'Expected to promote exactly one account, updated %; roll back',
               affected;
       END IF;

       RAISE NOTICE 'Promoted exactly one account; updated=%', affected;
   END
   $$;

   COMMIT;
   ```

   For `psql`, prefer `psql "$DATABASE_URL" -v ON_ERROR_STOP=1`. `$DATABASE_URL`
   may use PostgreSQL `postgresql://`; `psql` accepts it. Never run this SQL
   against unintended database/schema. `DO` checks are inside transaction; outer
   `BEGIN` + error + `ROLLBACK` protects interactive use. On error `COMMIT`
   must not replace `ROLLBACK`.
5. **Verify exactly one intended account was updated.** `GET DIAGNOSTICS`
   verifies `ROW_COUNT=1`, and commit verifies output `Promoted exactly one
   account; updated=1`. Independently run:

   ```sql
   SELECT id, full_name, email, role, is_active
   FROM users
   WHERE email = 'you@example.com'
     AND role = 'admin';

   SELECT COUNT(*) AS promoted_count
   FROM users
   WHERE email = 'you@example.com'
     AND role = 'admin';

   SELECT id, email, role
   FROM users
   WHERE role = 'admin'
   ORDER BY id;
   ```

   First query returns one intended row; `promoted_count = 1`; final query
   lists all `admin` accounts—ensure no unintended admins. Verify
   `role='user'` counts separately if needed. Check nothing else changed:
   `full_name`, `email`, `password_hash`, `is_active`, `created_at`, and all
   existing data remain intact; only `role` (+ `updated_at`) changed on that
   account. `id`, `email`, `password_hash`, `full_name`, timestamps other than
   `updated_at`, and `users` rows were not recreated.
6. **Login again** to receive a JWT (or reuse current token—server checks
   current DB `role` on every request; a `role='user'` claim inside an older
   JWT does not override DB `admin`):

   ```bash
   curl -X POST http://127.0.0.1:8000/api/v1/auth/login \
     -H 'Content-Type: application/json' \
     -d '{"email":"you@example.com","password":"change_me_long_enough"}'
   ```

   Use returned `access_token`; test protected `GET /api/v1/auth/me`; test
   admin `PATCH /api/v1/users/{user_id}/role`. `GET /api/v1/users/{user_id}/role`
   is **not** an endpoint; only `PATCH`. Test a regular `user` receives `403`;
   invalid/missing/expired token receives `401`. Test target user id exists
   (`404`) and `role` is `admin` or `user` (`422`).

### First admin on Render

Same steps after approved deployment; base URL is `https://YOUR_SERVICE.onrender.com`
instead of `http://127.0.0.1:8000`. Register through public API. Run promotion
SQL in Render PostgreSQL query console / `psql` using **Render's correct
production database**, not local `Devora`. Do not change Render production
settings or promote any account without approval.

---

## Render deployment (prepare only; do not deploy without approval)

No `render.yaml`, production environment change, database change, or deployment
has been made. Create a Render **Web Service** only when approved.

### Service settings

| Setting | Value |
|---------|-------|
| Runtime | Python **3.11+** (Render `PYTHON_VERSION=3.11` or newer) |
| Root Directory | Folder containing `app/`, `alembic/`, `requirements.txt`, `alembic.ini`; if your Git repo has a `devora/` subfolder, choose `devora` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Pre-deploy Command (paid web service, if available) | `alembic upgrade head` |
| Health Check Path | `/health` (or `/health/ready` after migrations) |

`alembic upgrade head` is recommended as Render **Pre-deploy Command**, which
Render runs once after build and before traffic switches. It is available for
paid web services. **Do not put migrations in `startCommand` when multiple
instances/workers can start concurrently.** If Pre-deploy is unavailable, run
`alembic upgrade head` as a separate one-off release job before starting the
web service; only for a known single-instance service, use:

```bash
alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Render supplies `PORT`. Commands run relative to **Root Directory**. The app
does not call `create_all`, `drop`, `DROP`, `TRUNCATE`, `DELETE`, or recreate
`users`. Revision `0002_users` preserves existing `users` data. Back up
PostgreSQL before any production migration.

### Render environment variables (secrets/config only; no real secrets in Git)

```dotenv
APP_NAME=DEVORA
APP_TITLE=DEVORA – Intelligent Resource & Asset Management System
APP_VERSION=1.0.0
APP_ENV=production
DEBUG=false
API_V1_PREFIX=/api/v1

DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DATABASE_NAME
# Render PostgreSQL can provide DATABASE_URL; Internal Database URL is preferred.
# `postgresql://` and `postgres://` are normalized to `postgresql+psycopg://`.
# Explicit `postgresql+psycopg://` also works. Append `?sslmode=require` only if required.
# Alternative when DATABASE_URL is unset:
# POSTGRES_USER=...
# POSTGRES_PASSWORD=...
# POSTGRES_HOST=...
# POSTGRES_PORT=5432
# POSTGRES_DB=...

JWT_SECRET_KEY=replace_with_strong_random_secret_from_render_secret
ACCESS_TOKEN_EXPIRE_MINUTES=60
CORS_ORIGINS=https://your-frontend.example.com
```

- `DATABASE_URL`, when non-empty, overrides all `POSTGRES_*`. Credentials in
  the URL must be URL-encoded. Match PostgreSQL database name **exactly**
  (including case); `Devora` and `devora` are different if created quoted.
- `DATABASE_URL` scheme `postgresql://`, `postgres://`, or
  `postgresql+psycopg://`; Psycopg 3 is installed. Do not use `postgresql+psycopg2`.
- `POSTGRES_PORT=5432`, `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`,
  `DATABASE_URL`, etc. are **environment variables**, not `.env` commits.
- `JWT_SECRET_KEY` is required. Generate a new production value (never reuse
  local/development secrets):

  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```

  Put output in Render **Environment → Secret**, not repository `.env`.
  `.env`, `.env.*`, and real secrets are gitignored; `.env.example` contains
  placeholders only. `ACCESS_TOKEN_EXPIRE_MINUTES` is integer minutes
  (default `60`). JWT algorithm is pinned to **HS256**.
- `CORS_ORIGINS`, if set, is a comma-separated explicit HTTPS origin list;
  no `*`; no credentials; no regex. Leave unset for no cross-origin browser
  access. `CORS_ORIGINS=https://app.example.com,https://admin.example.com`.
- Keep `DEBUG=false`. App startup fails if `JWT_SECRET_KEY` is missing or if
  `ACCESS_TOKEN_EXPIRE_MINUTES` cannot be parsed. App startup does not verify
  migration state; Pre-deploy `alembic upgrade head`, then `alembic check`
  before switching traffic. Verify `GET /health`, `GET /health/ready`.

Render **PostgreSQL** environment can supply `DATABASE_URL`; use a strong DB
password, `pg_dump` backup, SSL settings required by your provider, and a
private/internal connection where supported. Free/ephemeral databases,
restarts, or expiration can lose data; choose persistence according to your
Render plan; verify backups. No production database settings have been changed.

### Smoke test after approved deployment

```bash
curl https://YOUR_SERVICE.onrender.com/health
curl https://YOUR_SERVICE.onrender.com/health/ready
curl -X POST https://YOUR_SERVICE.onrender.com/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"full_name":"First Admin","email":"you@example.com","password":"change_me_long_enough"}'
curl -X POST https://YOUR_SERVICE.onrender.com/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"you@example.com","password":"change_me_long_enough"}'
```

Replace `change_me_long_enough` with a strong password; `change_me_long_enough`
is only an example request value, not a committed secret. Registration always
creates `role='user'`; promote first admin separately (below).

---

## 9. API endpoints

### Health
| Method | Path             | Description             | Auth   |
|--------|------------------|-------------------------|--------|
| GET    | `/`              | Service info            | Bearer |
| GET    | `/health`        | Liveness check          | Public |
| GET    | `/health/ready`  | Database readiness      | Public |

### Authentication & Users
| Method | Path                            | Description                              | Auth      |
|--------|---------------------------------|------------------------------------------|-----------|
| POST   | `/api/v1/auth/register`         | Register `user`; hashed password         | Public    |
| POST   | `/api/v1/auth/login`            | Issue JWT access token                   | Public    |
| GET    | `/api/v1/auth/me`               | Current user                             | Bearer    |
| PATCH  | `/api/v1/users/{user_id}/role`  | Set `role`: `admin` / `user`             | **Admin** |

```json
POST /api/v1/auth/register
{"full_name": "Jane Doe", "email": "jane@example.com", "password": "secure-password"}

POST /api/v1/auth/login
{"email": "jane@example.com", "password": "secure-password"}
```

Response (login):

```json
{"access_token": "<jwt>", "token_type": "bearer", "expires_in": 3600}
```

```bash
curl -H "Authorization: Bearer <access_token>" http://127.0.0.1:8000/api/v1/assets
```

**Everything requires Bearer auth except:** `GET /health`, `GET /health/ready`,
`POST /api/v1/auth/register`, `POST /api/v1/auth/login`. Regular `user` can use
all protected business endpoints; `admin` additionally can call
`PATCH /api/v1/users/{user_id}/role`.

### Assets
| Method | Path                            | Description                              |
|--------|---------------------------------|------------------------------------------|
| POST   | `/api/v1/assets`                | Register a new asset                     |
| GET    | `/api/v1/assets`                | List all assets (`skip`, `limit`)        |
| GET    | `/api/v1/assets/{asset_id}`     | Retrieve asset details                   |
| PUT    | `/api/v1/assets/{asset_id}`     | Update asset information                 |
| DELETE | `/api/v1/assets/{asset_id}`     | Delete an asset                          |
| GET    | `/api/v1/assets/{asset_id}/history` | Asset activity history               |

Asset fields: `name`, `asset_tag`, `description`, `category_id`,
`location_id`, `condition`, `status`, `id`, `created_at`, `updated_at`.
`asset_tag` (unique identifier) is generated if omitted on creation.

Example:

```json
POST /api/v1/assets
{
  "name": "Dell Latitude 7450",
  "asset_tag": "CMP-0001",
  "description": "Office laptop",
  "category_id": 1,
  "location_id": 1,
  "condition": "good"
}
```

### Categories
| Method | Path                              | Description                          |
|--------|-----------------------------------|--------------------------------------|
| POST   | `/api/v1/categories`              | Create a category                    |
| GET    | `/api/v1/categories`              | List categories                      |
| GET    | `/api/v1/categories/{id}`         | Retrieve a category                  |
| PUT    | `/api/v1/categories/{id}`         | Update a category                    |
| PATCH  | `/api/v1/categories/{id}`         | Update a category (partial)          |
| DELETE | `/api/v1/categories/{id}`         | Delete when safe (no assets inside)  |

### Locations
| Method | Path                                 | Description                     |
|--------|--------------------------------------|---------------------------------|
| POST   | `/api/v1/locations`                  | Register location/department    |
| GET    | `/api/v1/locations`                  | List locations                  |
| GET    | `/api/v1/locations/{id}`             | Retrieve a location             |
| PUT    | `/api/v1/locations/{id}`             | Update a location               |
| GET    | `/api/v1/locations/{id}/assets`      | View assets by location         |
| POST   | `/api/v1/locations/{id}/assets/{asset_id}` | Assign asset to location  |

### Allocations
| Method | Path                                     | Description                        |
|--------|------------------------------------------|------------------------------------|
| POST   | `/api/v1/allocations`                    | Assign asset to person/department  |
| GET    | `/api/v1/allocations`                    | List allocations                   |
| POST   | `/api/v1/allocations/{allocation_id}/return` | Record return                |

```json
POST /api/v1/allocations
{
  "asset_id": 1,
  "allocated_to": "Jane Doe",
  "recipient_type": "person",
  "allocation_date": "2026-12-09T09:00:00Z",
  "notes": "For lab session"
}
```

`recipient_type`: `person` | `department`. `allocation_date` optional (defaults
to now). Returns `409 Conflict` if the asset is not `available`. On return, an
optional body `{"return_date": "..."}` may be sent; it defaults to now.

### Maintenance
| Method | Path                                | Description                              |
|--------|-------------------------------------|------------------------------------------|
| POST   | `/api/v1/maintenance`               | Create maintenance record                |
| GET    | `/api/v1/maintenance`               | List maintenance records                 |
| PATCH  | `/api/v1/maintenance/{id}`          | Update status / description / date / cost|

```json
POST /api/v1/maintenance
{
  "asset_id": 1,
  "description": "Replace keyboard",
  "maintenance_date": "2026-12-09T10:00:00Z",
  "cost": "49.99",
  "status": "scheduled"
}
```

### Dashboard
| Method | Path                       | Description                 |
|--------|----------------------------|-----------------------------|
| GET    | `/api/v1/dashboard/stats`  | Aggregate statistics        |

### Errors
- `422 Unprocessable Entity` – request validation errors (Pydantic/FastAPI;
  sensitive `input` is removed); sanitized `{"detail": [...], "error":
  "ValidationError"}` bodies.
- `400 Bad Request` – business rule violations.
- `401 Unauthorized` – missing/invalid/expired Bearer token; inactive/unknown
  user; invalid login; `WWW-Authenticate: Bearer`.
- `403 Forbidden` – authenticated user lacks required role (`admin`).
- `404 Not Found` – `{"detail": "...", "error": "NotFoundError"}` for missing
  resources.
- `409 Conflict` – duplicates, unavailable asset, unsafe delete, …
- `503 Service Unavailable` – database unreachable (check configuration /
  migrations); SQL / connection details are not leaked.

---

## 10. Testing

```bash
python -m pytest
```

- Tests run against an **isolated in-memory SQLite test database**; they do
  **not** touch production PostgreSQL or require PostgreSQL to be running.
- Coverage includes:
  - `Asset` class, object creation, independent instance data
  - public / protected / private attribute behavior, name mangling
  - `update_condition`, `display_info`, `get_asset_id`
  - Asset CRUD + duplicate asset_tag + condition/update history + 404s
  - Category creation / update / listing / safe delete
  - Location creation / assignment / view-by-location
  - Allocation + return; reject unavailable asset; status transitions
  - Maintenance create + update; status; cost; history; availability sync
  - Dashboard statistics (totals, available/allocated/under-maintenance,
    by category, by condition)
  - API endpoints end-to-end (FastAPI TestClient + isolated database)
  - Registration; bcrypt password hashing; login; JWT; `/me`; validation;
    duplicate email; inactive user; invalid/expired token; public/protected
    routes; `admin` / `user` RBAC; `PATCH /users/{id}/role`; `role` constraint

*PostgreSQL integration can also be verified when a PostgreSQL server is
available: `alembic upgrade head`, `alembic check`, live endpoint checks, and
transaction-rolled-back CRUD smoke tests. The automated test suite intentionally
does not require PostgreSQL.*

---

## 11. Project structure

```
devora/
├── app/
│   ├── main.py                     # FastAPI app factory + root + error handlers
│   ├── core/
│   │   ├── config.py               # env-based Settings (no secrets in code)
│   │   ├── database.py             # engine, SessionLocal, Base, get_db
│   │   ├── exceptions.py           # NotFound, Conflict, Business, Auth...
│   │   └── security.py             # bcrypt password hashing + JWT
│   ├── models/
│   │   ├── asset.py                # Asset (+ AssetStatus)
│   │   ├── category.py             # Category
│   │   ├── location.py             # Location
│   │   ├── allocation.py           # Allocation (+ status / recipient type)
│   │   ├── maintenance.py          # MaintenanceRecord (+ status)
│   │   ├── history.py              # AssetHistory (+ HistoryEventType)
│   │   └── user.py                 # User (+ UserRole: admin / user)
│   ├── schemas/
│   │   ├── asset.py
│   │   ├── category.py
│   │   ├── location.py
│   │   ├── allocation.py
│   │   ├── maintenance.py
│   │   ├── history.py
│   │   ├── dashboard.py
│   │   ├── user.py                 # register/login/response/role schemas
│   │   └── common.py
│   ├── services/
│   │   ├── asset_service.py
│   │   ├── category_service.py
│   │   ├── location_service.py
│   │   ├── allocation_service.py
│   │   ├── maintenance_service.py
│   │   ├── history_service.py
│   │   ├── dashboard_service.py
│   │   └── auth_service.py
│   ├── repositories/
│   │   ├── asset_repository.py
│   │   ├── category_repository.py
│   │   ├── location_repository.py
│   │   ├── allocation_repository.py
│   │   ├── maintenance_repository.py
│   │   ├── history_repository.py
│   │   └── user_repository.py
│   ├── api/
│   │   ├── dependencies.py         # Bearer auth + admin/user authorization
│   │   └── routes/
│   │       ├── assets.py
│   │       ├── categories.py
│   │       ├── locations.py
│   │       ├── allocations.py
│   │       ├── maintenance.py
│   │       ├── history.py
│   │       ├── dashboard.py
│   │       ├── health.py
│   │       ├── auth.py
│   │       └── users.py
│   └── oop_demo/
│       ├── asset_oop.py            # teaching `Asset` class
│       └── demo.py                 # `python -m app.oop_demo.demo`
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 20261209_0001_initial_schema.py
│       └── 20261211_0001_add_users_role.py
├── tests/
│   ├── test_oop_asset.py
│   ├── test_asset_crud.py
│   ├── test_categories.py
│   ├── test_locations.py
│   ├── test_allocations.py
│   ├── test_maintenance.py
│   ├── test_dashboard.py
│   ├── test_history.py
│   ├── test_api.py
│   └── test_auth.py
├── alembic.ini
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 12. OOP demonstration command

```bash
python -m app.oop_demo.demo
```

## 13. Backend run command

```bash
uvicorn app.main:app --reload
```

## 14. Testing command

```bash
python -m pytest
```
