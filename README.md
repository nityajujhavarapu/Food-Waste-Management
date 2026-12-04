# Intelligent Food Waste Management and Redistribution Platform

FoodLoop connects food donors (restaurants, supermarkets, hostels and event organizers) with recipient organizations such as NGOs and food charities. Donors can manage food-safe listings and review requests; recipients can discover, filter and reserve available quantities. It includes weighted matching, expiry monitoring, notifications and pickup/delivery tracking.

## Project structure

- `frontend/` — React, Vite, Tailwind CSS, Recharts and Lucide React
- `backend/` — FastAPI, SQLAlchemy, JWT authentication and Alembic
- `backend/app/models.py` — users, donor/NGO profiles, donations, requests, pickup/delivery, notifications and donation history

## Requirements

- Node.js 20+ and npm
- Python 3.11+
- PostgreSQL 14+ for the PostgreSQL-backed setup (SQLite remains available for zero-setup development and tests)

## Run locally

1. **Start the API**

   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   Copy-Item .env.example .env
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

   The API is at `http://localhost:8000`; interactive API documentation is at `http://localhost:8000/docs`. For a zero-setup SQLite run, leave the example `DATABASE_URL` unchanged. The backend creates missing tables on startup for quick local development; Alembic manages schema revisions.

2. **Start the frontend** in another terminal:

   ```powershell
   cd frontend
   Copy-Item .env.example .env
   npm install
   npm run dev
   ```

   Open `http://localhost:5173`. The Vite app calls `http://localhost:8000/api` by default.

## PostgreSQL configuration

Start a local PostgreSQL 16 database with Docker Compose:

```powershell
docker compose up -d postgres
Copy-Item backend\.env.postgres.example backend\.env
```

Or create a PostgreSQL database manually and set `DATABASE_URL` in `backend/.env`:

```dotenv
DATABASE_URL=postgresql+psycopg://foodloop:your-password@localhost:5432/foodloop
SECRET_KEY=replace-with-a-long-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=60
CORS_ORIGINS=http://localhost:5173
```

Then run `alembic upgrade head` from `backend/` and start the API. Use a unique, randomly generated secret key and a restricted database account outside local development. Set `CORS_ORIGINS` to the exact frontend origin(s), comma-separated. Donation records, requests, reservations, notifications and history are persisted by SQLAlchemy in the configured PostgreSQL database; image files are stored under `backend/uploads/` and their paths are persisted in the database.

## Administrator account

Public registration only allows donor and recipient roles. To provision a platform administrator, set `ADMIN_EMAIL`, `ADMIN_PASSWORD` (at least 12 characters) and optionally `ADMIN_NAME` in the backend environment, then run:

```powershell
python -m app.create_admin
```

The command refuses to overwrite an existing account.

## Donation workflow API

- `POST /api/auth/register` — create a donor or recipient account and profile; returns a bearer token
- `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `PATCH /api/auth/me`
- `GET /api/dashboard/stats` — authenticated, role-scoped dashboard totals
- `GET /api/donations` — role-scoped listings; supports search, category, minimum/maximum available quantity, expiry cutoff, location and newest/expiry sorting
- `GET /api/donations/categories`, `GET /api/donations/{id}` — available categories and full donation detail
- `POST /api/donations/images` — validate and upload a JPEG, PNG or WebP image (5 MB maximum)
- `POST /api/donations`, `PATCH /api/donations/{id}`, `DELETE /api/donations/{id}` — create, edit and cancel donor listings
- `GET /api/requests`, `POST /api/requests` — view role-scoped requests and reserve food with requested quantity, meals, pickup preferences and notes
- `PATCH /api/requests/{id}/decision` — donor accepts or rejects a pending request
- `PATCH /api/requests/{id}/schedule`, `PATCH /api/requests/{id}/progress` — record pickup scheduling, pickup and delivery
- `PATCH /api/requests/{id}/tracking` — record pickup initiation, collection confirmation, delivery initiation and recipient confirmation
- `GET /api/matching/donation/{id}`, `GET /api/matching/recommendations` — ranked donor/NGO and recipient/donation matches
- `GET /api/notifications`, `GET /api/notifications/unread-count`, `PATCH /api/notifications/{id}/read`, `POST /api/notifications/read-all`
- `GET /api/health`

Passwords use Argon2 hashing. JWTs are short-lived and the API checks account status and role permissions on protected operations. The browser keeps the bearer token in session storage and clears it on sign-out.

## Database and migrations

SQLAlchemy models define the relational schema with foreign keys and relationships. A conditional workflow migration preserves existing donation/request records and normalizes legacy statuses. New schema revisions can be generated with `alembic revision --autogenerate -m "describe change"` from `backend/`, then applied with `alembic upgrade head`.

Request submission reserves quantity with a database conditional update while holding the donation row lock. This prevents concurrent organizations from reserving more than the remaining quantity on PostgreSQL; rejected requests release their reservations. All listing/request changes are recorded in donation history and donor/recipient notifications.

## Matching, expiry and analytics

Matching uses configurable 30% expiry, 25% distance, 20% quantity, 15% category and 10% pickup weights. Missing coordinates receive a neutral distance score and expired donations are never recommended. The default values can be overridden with `EXPIRY_WEIGHT`, `DISTANCE_WEIGHT`, `QUANTITY_WEIGHT`, `CATEGORY_WEIGHT`, `PICKUP_WEIGHT` and `EXPIRY_CHECK_INTERVAL_MINUTES`.

The dashboard derives counts and quantities from SQLAlchemy records. Available, reserved, requested, collected and delivered quantities are reported separately for each quantity unit; quantities using different units are never added together. A request reserves stock only once, is returned to available quantity if rejected or cancelled before pickup, and is not counted again as delivered after pickup. `delivered_quantity` comes from pickup/delivery records and falls back to the reserved request quantity only for legacy or progress-endpoint records that do not store an explicit confirmed delivered quantity.

Waste-reduction figures count unique delivered donation requests, not donation listings. “People served” is an explicit planning estimate of four people per delivered request. It is not a measured household or meal count.

## Current scope

Donors can create, edit, cancel and track listings through available, requested, accepted, pickup-scheduled, picked-up, delivered, expired and cancelled states. Recipient organizations can search/filter discovery listings, submit quantity and meal requests, follow matching scores and pickup progress, and manage notification history.
