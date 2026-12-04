# Pocket Ledger — Personal Expense & Finance Tracker

Pocket Ledger is a full-stack personal finance tracker for recording income and expenses, managing monthly budgets, and reviewing spending trends. It stores amounts as integer paise and gives each account an isolated ledger.

## Architecture

```mermaid
flowchart LR
    Browser[React + TypeScript SPA]
    Proxy[Same-origin /api proxy]
    API[FastAPI + SQLAlchemy]
    DB[(PostgreSQL 17)]
    Browser --> Proxy --> API --> DB
```

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, React Router, Axios, and Chart.js.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic, and PostgreSQL.
- **Deployment:** Docker Compose for local development; Render Blueprint for a managed PostgreSQL database, API service, and static SPA.
- **Ledger model:** Income and expenses share a typed transaction model. Currency is INR; the API accepts decimal rupees and persists integer paise.

## Features

- Registration, login, refresh, and logout with secure cookie-based sessions.
- Income and expense transaction CRUD with category ownership and archive protections.
- Server-side keyword/date/category/type filters, allowlisted sorting, and pagination.
- Streaming CSV export using the active ledger filters.
- Monthly budgets with carry-forward, dashboard KPIs, category breakdown, six-month trend, and recent activity.
- Custom categories alongside shared, read-only system defaults.

## Security highlights

- Passwords use Argon2id hashing.
- Access and refresh JWTs use HttpOnly cookies; token-version checks invalidate existing sessions on logout.
- Mutating requests use a double-submit CSRF cookie/header check with constant-time comparison.
- Per-user queries enforce tenant isolation.
- Money uses integer paise in storage rather than floating-point database values.
- CSV text is neutralized against spreadsheet formula injection.
- The backend container runs as a non-root user; production cookies are marked `Secure`.

## Run locally with Docker Compose

Prerequisites: Docker Desktop with Compose, and ports `3000`, `5432`, and `8000` available.

```powershell
docker compose up --build -d
docker compose ps
```

The backend waits for PostgreSQL, runs `alembic upgrade head`, then starts Gunicorn with Uvicorn workers. Compose health checks gate the frontend on backend readiness.

- App: <http://localhost:3000>
- API health: <http://localhost:8000/api/v1/health>
- OpenAPI docs: <http://localhost:8000/docs>

Load the demo account and ledger data:

```powershell
docker compose exec backend python -m app.scripts.seed
```

The Compose database credentials and fallback JWT secret are **local-development values only**. Do not reuse them for a public deployment. To stop the app while preserving local database contents:

```powershell
docker compose down
```

To delete the local PostgreSQL volume as well, use `docker compose down -v`.

## Manual development setup

Prerequisites: Python 3.12+, PostgreSQL 17, and Node.js 20.19+.

1. Create a PostgreSQL database and user, then configure the backend environment:

   ```powershell
   cd backend
   Copy-Item .env.example .env
   ```

   Set `DATABASE_URL` to an async PostgreSQL URL, for example:

   ```text
   DATABASE_URL=postgresql+asyncpg://expense:your-local-password@localhost:5432/expense_tracker
   JWT_SECRET_KEY=replace-with-a-random-secret-at-least-32-characters
   ENVIRONMENT=local
   ACCESS_TOKEN_COOKIE_SECURE=false
   REFRESH_TOKEN_COOKIE_SECURE=false
   CSRF_COOKIE_SECURE=false
   ```

2. Install backend dependencies and start the API:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -e .
   alembic upgrade head
   python -m uvicorn app.main:app --reload
   ```

   For backend tests and linting, also install the development tools declared in `pyproject.toml`:

   ```powershell
   python -m pip install httpx pytest pytest-asyncio ruff aiosqlite
   ```

3. In a separate terminal, install and start the frontend:

   ```powershell
   cd frontend
   npm ci
   npm run dev
   ```

   Vite proxies `/api` to `http://localhost:8000`. Open the URL printed by Vite (normally <http://localhost:5173>).

## Demo account and sample data

Run the seeder after applying migrations:

```powershell
cd backend
python -m app.scripts.seed
```

Default demo credentials:

```text
Email:    demo@example.com
Password: DemoPass@123
```

The seeder ensures system categories, two demo-owned categories, six monthly budgets, and six months of income/expense activity relative to the current date. Transaction IDs are deterministic; repeated runs add no duplicate seed rows and do not overwrite existing user edits. If the demo user already exists, the seeder does not reset that account's password. The demo credentials are public sample credentials—never use this account for private data.

## API overview

All endpoints are under `/api/v1`.

| Area | Routes |
| --- | --- |
| Health | `GET /health` |
| Authentication | `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`; `GET /auth/me` |
| Categories | `GET/POST /categories`; `PATCH/DELETE /categories/{category_id}`; archive toggle at `/categories/{category_id}/archive` |
| Transactions | `GET/POST /transactions`; `GET/PATCH/DELETE /transactions/{transaction_id}`; filtered `GET /transactions/export` |
| Budgets | `GET/PUT /budgets/{YYYY-MM}` |
| Analytics | `GET /analytics/dashboard?month=YYYY-MM` |

Interactive API documentation is available at `/docs` when the backend is running.

## Tests and checks

Run from `backend/`:

```powershell
python -m pytest
ruff check .
```

The test suite defaults to SQLite for fast isolated tests. To use another async test database, set `TEST_DATABASE_URL`.

Run from `frontend/`:

```powershell
npm run typecheck
npm run lint
npm run build
```

## Deploy to Render

The repository includes [`render.yaml`](./render.yaml), which defines:

1. A managed PostgreSQL database.
2. A Docker-based FastAPI web service. Its container applies Alembic migrations before starting Gunicorn.
3. A React static site with an `/api/*` rewrite to the public API service URL and an SPA fallback to `/index.html`.

To deploy:

1. Push the repository to a Git provider connected to Render.
2. In Render, create a **Blueprint** from the repository and review the service/database plans and their current prices before applying.
3. The Blueprint generates `JWT_SECRET_KEY` and sets all three cookie `Secure` flags to `true`. `DATABASE_URL` is sourced from the managed database; the backend normalizes Render's PostgreSQL URL to the async SQLAlchemy driver.
4. If Render assigns the API service a different public hostname, update the static site's `/api/*` rewrite destination in `render.yaml` to that hostname.
5. Once the API health check is green, optionally run `python -m app.scripts.seed` from the API service shell to create the public demo account. Do not run it if you do not want demo data in that database.

The rewrite keeps browser requests and auth cookies on the static site's origin; the browser does not need cross-origin cookie or CORS configuration. Render and local Docker deployments use different proxy layers: Render's static-site rewrite targets the API's public URL, while the Compose Nginx container proxies to the internal `backend` service.
