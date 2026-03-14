# InvicSuX Backend

FastAPI monolith for the CoreInventory hackathon project.

## Quick start

1. Create a virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Start PostgreSQL with `docker compose up -d postgres`.
5. Run `alembic upgrade head`.
6. Run `uvicorn app.main:app --reload`.

## Auth endpoints

- `POST /api/v1/auth/signup`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `POST /api/v1/auth/forgot-password/request-otp`
- `POST /api/v1/auth/forgot-password/reset`
- `GET /api/v1/auth/me`
