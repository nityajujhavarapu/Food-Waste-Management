# FoodLoop - Intelligent Food Waste Management and Redistribution Platform

FoodLoop is a full-stack platform that connects food donors with recipient organizations through role-based donation management, weighted NGO matching, expiry monitoring, notifications and pickup/delivery tracking.

## Problem Statement

Food surplus is often difficult to distribute before it becomes unsafe or unusable. FoodLoop provides a searchable, trackable workflow from listing surplus food to confirmed delivery.

## Objectives

- Reduce avoidable food waste.
- Help donors publish and manage surplus food listings.
- Help NGOs discover suitable nearby donations.
- Support accepted-request, pickup and delivery workflows.
- Provide role-specific analytics and platform-wide administration.

## Key Features

- JWT authentication with donor, recipient and administrator roles.
- Donation creation, editing, cancellation and status management.
- Quantity reservations and overbooking protection.
- Weighted matching for expiry urgency, distance, quantity, category and pickup window.
- Expiry monitoring and expired-donation exclusion.
- Notifications for requests, pickups and delivery updates.
- Pickup and delivery tracking.
- Live dashboard quantities and role-specific statistics.
- Administrator user directory, analytics, CSV export and demo controls.

## User Roles

- **Food donor:** lists and manages food, reviews requests and tracks fulfillment.
- **Recipient organization:** discovers food, submits requests and follows deliveries.
- **Administrator:** views platform analytics, manages user activation and exports donation data.

## Technology Stack

- React 18 and Vite
- Tailwind CSS
- Recharts
- Lucide React
- Python 3.11 and FastAPI
- SQLAlchemy and Alembic
- SQLite for the current local development configuration
- JWT bearer authentication

PostgreSQL 16 configuration is supported through environment settings and Docker Compose; PostgreSQL is not required for the default SQLite setup.

## Project Architecture

The frontend communicates with the FastAPI backend through REST endpoints. SQLAlchemy maps authenticated users and organization profiles to donations, requests, pickup records, notifications and donation history. Role authorization is enforced in backend route dependencies.

## Project Directory Structure

```text
backend/
  app/
    routes/
    services/
    models.py
    schemas.py
    seed_demo.py
  migrations/
  requirements.txt
frontend/
  src/
    components/
    context/
    hooks/
    layouts/
    pages/
    services/
docker-compose.yml
README.md
```

## Intelligent Matching Algorithm

The backend matching service calculates NGO suitability using configurable weighted factors:

- Expiry urgency: 30%
- Distance: 25%
- Quantity compatibility: 20%
- Food category/dietary compatibility: 15%
- Pickup availability: 10%

Expired donations and donations without available quantity are excluded.

## Expiry Monitoring

The backend expiry worker updates expired records and dashboard values. The matching endpoints also trigger expiry evaluation before returning recommendations.

## Notification System

Notifications are stored in SQLAlchemy and retrieved through the notification API. Request, pickup, delivery, donation and expiry events create role-specific updates in the notification center.

## Pickup and Delivery Tracking

Accepted requests can be scheduled, collected and delivered through existing request and tracking endpoints. Quantity collection and confirmation values are stored in pickup/delivery records.

## Administrator Dashboard

The administrator dashboard uses database-backed category, donor, NGO, monthly, delivered and expired analytics. It also supports user activation/deactivation, CSV export, and authenticated demo restore/reset operations.

## Database Information

The default local database is SQLite at `backend/food_waste.db`. The file is local runtime data and is excluded from Git. PostgreSQL can be enabled through `DATABASE_URL` and the supplied Docker Compose service.

## Installation

Requirements:

- Node.js 20 or newer
- Python 3.11 or newer

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend URL: http://127.0.0.1:8000  
Interactive API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 2. Frontend

Open a second terminal:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev -- --host 127.0.0.1
```

Frontend URL: http://127.0.0.1:5173/

## Environment Configuration

Copy the supplied example environment files:

- `backend/.env.example` for SQLite
- `backend/.env.postgres.example` for PostgreSQL
- `frontend/.env.example` for the frontend API URL

Do not commit `.env` files or generated database files. Generate a unique secret key for any deployed environment.

To use PostgreSQL locally:

```powershell
docker compose up -d postgres
Copy-Item backend/.env.postgres.example backend/.env
cd backend
python -m alembic upgrade head
```

## Demo Account Information

The seeding system creates three donor accounts, three recipient accounts and one administrator account. Account emails are listed in the seed script and in the administrator interface. Demo credentials are for local demonstration only and must not be reused for private or production systems.

## Demo Data Seeding

From `backend/`:

```powershell
python -m app.seed_demo
```

The seeder is idempotent and recreates 12 donations and 8 connected requests. Running it again does not duplicate its demo records.

The administrator page provides authenticated demo restore/reset controls. Reset removes only demo-marked records and preserves genuine data.

## API Documentation

Swagger documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Main API groups include authentication, dashboard, donations, requests, matching, notifications and administration.

## Contributors

- Project development team

Nitya J 
Madhav J
Yuvram L
Jayasuriya S
Rishwanth VS

## Future Enhancements

- Mobile application
- Route optimization
- SMS or email notification delivery
- Advanced reporting and PDF exports
- External mapping integration
- Production deployment and managed database hosting
