# InvicSuX

InvicSuX is a full-stack Inventory Management System designed to help
businesses manage products, monitor stock levels, and organize warehouse
inventory efficiently.
The system includes a FastAPI + PostgreSQL backend, an Angular 19 web
frontend, and a Flutter mobile application.

The goal of InvicSuX is to provide a modern, scalable, and easy-to-use
inventory platform for warehouse staff, inventory managers, and
administrators with real-time tracking and centralized stock management.

------------------------------------------------------------------------

# Tech Stack

## Backend

-   Python 3.12
-   FastAPI
-   SQLAlchemy 2.x
-   Alembic
-   asyncpg
-   PostgreSQL

## Web Frontend

-   Angular 19
-   TypeScript
-   SCSS

## Mobile App

-   Flutter
-   Dart
-   Provider State Management

## Security

-   JWT Access & Refresh Tokens
-   bcrypt password hashing
-   OTP password reset
-   Audit logging

------------------------------------------------------------------------

## Project Structure

#### backend/ → FastAPI monolith, Alembic migrations, PostgreSQL compose file, seed utilities
#### frontend/ → Angular 19 admin panel and operations UI 
#### invicsux-app/ → Flutter mobile application

------------------------------------------------------------------------

## Prerequisites

-   Python 3.12.x
-   Node.js 20.x or newer
-   PostgreSQL 16+ or Docker Desktop
-   Flutter SDK

------------------------------------------------------------------------

## 1. Database Setup

Option A: Docker PostgreSQL

From the workspace root:

    cd backend
    docker compose up -d postgres

This starts PostgreSQL on:

localhost:5433

Option B: Local PostgreSQL

Create a database named:

invicsux

Then update backend/.env with your credentials if needed.

------------------------------------------------------------------------

## 2. Backend Setup

    cd backend
    py -3.12 -m pip install --user -r requirements.txt
    Copy-Item .env.example .env

Edit backend/.env if necessary.

Backend Environment Variables

The .env.example file contains:

-   APP_NAME
-   ENVIRONMENT
-   API_V1_PREFIX
-   SECRET_KEY
-   ACCESS_TOKEN_EXPIRE_MINUTES
-   REFRESH_TOKEN_EXPIRE_DAYS
-   OTP_EXPIRE_MINUTES
-   MAX_LOGIN_ATTEMPTS
-   ACCOUNT_LOCK_MINUTES
-   ALLOWED_CORS_ORIGINS
-   POSTGRES_SERVER
-   POSTGRES_PORT
-   POSTGRES_USER
-   POSTGRES_PASSWORD
-   POSTGRES_DB
-   DATABASE_URL
-   OTP_DEBUG_MODE

If DATABASE_URL is empty, the backend automatically builds it from the
POSTGRES_* variables.

------------------------------------------------------------------------

## 3. Database Migrations

Run from backend/:

    py -3.12 -m alembic upgrade head

Useful commands:

    alembic current
    alembic history
    alembic downgrade -1

------------------------------------------------------------------------

## 4. Demo Seed Command

Populate demo data:

    py -3.12 -m app.utils.seed_demo

This creates:

-   RBAC modules and permissions
-   Roles (SUPER_ADMIN, INVENTORY_MANAGER, WAREHOUSE_STAFF)
-   Demo users
-   Warehouses and locations
-   Products and categories
-   Suppliers and customers
-   Inventory operations (receipts, transfers, adjustments)
-   Stock ledger entries

Seed Login Accounts

admin001 / Admin@123!
manager01 / Manager@123!
staff001 / Staff@123!

------------------------------------------------------------------------

## 5. Run Backend

    cd backend
    py -3.12 -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

Backend URLs:

API: http://localhost:8000/api/v1
Docs: http://localhost:8000/docs
Health: http://localhost:8000/health

------------------------------------------------------------------------

## 6. Frontend Setup (Angular)

    cd frontend
    cmd /c npm install

Run Angular:

    cmd /c npm start

Default URL:

http://localhost:4200

If port is busy:

    cmd /c "npm start -- --port 4300"

------------------------------------------------------------------------

## 7. Flutter Mobile App Setup

Navigate to the Flutter app directory:

    cd invicsux-app
    flutter pub get

Run the app:

    flutter run

------------------------------------------------------------------------

# Mobile App Usage Example

    Navigator.push(
      context,
      MaterialPageRoute(builder: (context) => DashboardScreen()),
    );

    final inventoryProvider = Provider.of<InventoryProvider>(context);

    inventoryProvider.products;

Mobile App Features

-   Manage products
-   Track inventory levels
-   Monitor warehouse stock
-   Identify low stock items

------------------------------------------------------------------------

# Recommended First Run Order

### Backend:

    cd backend
    docker compose up -d postgres
    py -3.12 -m pip install --user -r requirements.txt
    Copy-Item .env.example .env
    py -3.12 -m alembic upgrade head
    py -3.12 -m app.utils.seed_demo
    py -3.12 -m uvicorn app.main:app --reload

### Frontend:

    cd frontend
    cmd /c npm install
    cmd /c npm start

### Mobile App:

    cd invicsux-app
    flutter pub get
    flutter run

------------------------------------------------------------------------

# Quick Verification Checklist

### After starting everything:

-   Login works in Angular UI
-   Dashboard shows inventory KPIs
-   Products page lists demo products
-   Operations pages show demo receipts and transfers
-   Stock ledger entries appear in history
-   Admin pages show roles and permissions

------------------------------------------------------------------------

## Troubleshooting

### Migration Issues

-   Ensure PostgreSQL is running
-   Confirm database invicsux exists
-   Re-run:

    py -3.12 -m alembic upgrade head

### Login Works but UI Empty

#### Run the seed again:

    py -3.12 -m app.utils.seed_demo

Frontend Cannot Reach Backend

### Check:

-   Backend running on port 8000
-   Correct CORS settings in .env
-   Frontend port allowed in ALLOWED_CORS_ORIGINS

------------------------------------------------------------------------

# Contributing

Pull requests are welcome.
For major changes, please open an issue first to discuss what you would
like to change.

Please ensure the project builds and tests successfully before
submitting changes.
