# WorkSim GCP infrastructure (manual / optional)

Provision in separate projects `worksim-dev`, `worksim-staging`, `worksim-prod` as needed.

## Minimum production-style setup

1. **Cloud SQL (PostgreSQL 15)** — private IP preferred; create DB user and database.
2. **Secret Manager** — store `DATABASE_URL` (sync + async URLs), Firebase service account JSON reference, webhook signing secrets.
3. **Cloud Run** — deploy the `backend/` container; set env vars and secrets; allow egress to Cloud SQL via VPC connector.
4. **Firebase** — Authentication (email/Google), Hosting for the frontend SPA build output.
5. **Cloud Storage** — buckets for documents and exports.
6. **Cloud Tasks & Scheduler** — wire HTTP targets to `/api/v1/workers/*` with auth as you harden beyond MVP.

Local development uses [docker-compose.yml](../docker-compose.yml) for PostgreSQL only.

## GitHub Actions

Workflows under `.github/workflows/` build and optionally deploy when repository secrets are configured:

- `GCP_SA_KEY`, `GCP_PROJECT`, `FIREBASE_SERVICE_ACCOUNT` (for deploy jobs)

Without secrets, CI still runs lint/build checks where implemented.
