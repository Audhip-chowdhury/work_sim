# WorkSim

HR training simulation platform (MVP): **FastAPI** backend, **React + Vite** frontend, **PostgreSQL** with row-level security, multi-tenant workspace.

## Quick start (local)

1. **Database (PostgreSQL on port 5432)**

   - **Docker Desktop must be running** (whale icon → “Engine running”).
   - From the **repository root** (`work_sim/`, where `docker-compose.yml` lives):

   ```powershell
   docker compose up -d
   ```

   **Windows helper** (starts Compose and waits until `5432` is open):

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\start-postgres.ps1
   ```

   If `alembic` or `seed` say **connection refused** to `localhost:5432`, Postgres is not up yet — fix Docker first, then run the commands again.

2. **Backend** (`backend/`)

   All of the following must be run from the **`backend/`** folder (where `alembic.ini` lives). If you run them from the repo root, you will see *No config file 'alembic.ini'* and *No module named 'app'*.

   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   ```

   Set `DATABASE_URL=postgresql+asyncpg://worksim:worksim@localhost:5432/worksim` and `DATABASE_URL_SYNC=postgresql://worksim:worksim@localhost:5432/worksim`, `DEBUG_AUTH=1`.

   ```bash
   alembic upgrade head
   python -m app.db.seed
   ```

   Seed prints `admin_user_id`, `admin_email` (`admin@worksim.local` by default), and `tenant_id`. There is **only one** app user after seed; use **`admin_user_id`** as the **Dev sign-in** UUID. Re-running seed removes any other users and resets demo data shape (50 employees with mixed statuses). Optional: `SEED_ADMIN_EMAIL` / `SEED_ADMIN_NAME` env vars.

   From `backend/` (either works):

   ```bash
   python main.py
   ```

   or:

   ```bash
   uvicorn app.main:app --reload --port 8080
   ```

   Do not run `python app/main.py` from inside `app/` — Python will not resolve the `app` package. Always run from `backend/` as above.

3. **Frontend** (`frontend/`)

   ```bash
   cd frontend
   npm install
   copy .env.example .env
   npm run dev
   ```

   Open `http://localhost:5173`, use **Dev sign-in** with the seeded user UUID. Pick the tenant in the header.

## Documentation

- [HR Training Platform](HR_Training_Platform_Design_Document%20(2).md)
- [System Architecture](WorkSim_System_Architecture.md)
- [SimCash / Payroll design](SimCash_Compensation_System_Design.md)
- [GCP / infra notes](infra/README.md)

## Mock webhooks

Outbound events post to `WEBHOOK_MOCK_URL` if set; the API exposes `POST /api/v1/webhooks/mock` to capture payloads during development.
