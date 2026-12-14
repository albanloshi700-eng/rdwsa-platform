# RDWSA

Membership and alumni platform for the Rangpur Division Students' Welfare Association: a public website,
member portal and administration area.

## Stack
- **Frontend:** HTML, CSS, vanilla ES modules (no build step), Lucide icons. Hosted on Vercel.
- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pytest. Hosted on Render.
- **Data:** Supabase PostgreSQL, Auth and Storage.

## Layout
```
frontend/   public pages, member/, admin/, assets/, vercel.json
backend/    app/ (models, schemas, routers, services, dependencies, utils, tests), devtools/
database/   schema.sql, indexes.sql, policies.sql, migrations/, seed_data/
docs/       requirements, database, API, security, deployment, user guides
```

## Features
Invitation-only registration (link or code, one use, expiring, revocable) · manual and CSV/XLSX member entry
with preview and duplicate detection · bulk invitations with delivery status · alumni directory with per-field
privacy · digital membership card with QR verification · news, events with registration, committees · roles,
account control, announcements, donations and expenses ledger, audit log.

## Try it on your computer (no Supabase account needed)
You need Python 3.12+ and a local PostgreSQL 15+.

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
createdb rdwsa_demo
cd backend
python -m devtools.local_demo postgresql://postgres:YOUR_PASSWORD@localhost:5432/rdwsa_demo
```
Open http://localhost:5500. API docs: http://localhost:8000/docs.

| Demo account | Email | Password |
|---|---|---|
| Administrator | admin@example.com | demo-password-123 |
| Member | member1@example.com | demo-password-123 |

Outgoing emails are written to `backend/dev_outbox/`. Demo mode uses a stand-in for Supabase
(`backend/devtools/mock_supabase.py`). It is for your own machine only.

## Run against a real Supabase project
```bash
cp backend/.env.example backend/.env        # then fill it in
cd backend
alembic upgrade head                        # tables, indexes, security policies, storage buckets
uvicorn app.main:app --reload               # terminal 1
python devtools/serve_frontend.py           # terminal 2, http://localhost:5500
```
Create the first administrator as described in [docs/deployment-guide.md](docs/deployment-guide.md).

## Environment variables
See [`backend/.env.example`](backend/.env.example). Required: `DATABASE_URL`, `SUPABASE_URL`,
`SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `INVITATION_PEPPER`. Production also needs
`APP_ENV=production`, `FRONTEND_URL`, `CORS_ORIGINS` and an email provider (registration needs it).
The only frontend setting is the API address in `frontend/assets/js/config.js`.

## Migrations
`0001` runs the three SQL files and is frozen once applied to a real database. For changes:
`alembic revision -m "add something"`, write `upgrade()`, and enable RLS on any new table.

## Tests
```bash
createdb rdwsa_test        # a disposable database: it is wiped on every run
cd backend
TEST_DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/rdwsa_test pytest app/tests
```

## Deployment and guides
[Deployment](docs/deployment-guide.md) · [Security](docs/security-guide.md) · [Database](docs/database-design.md) ·
[API](docs/api-documentation.md) · [Admin guide](docs/admin-guide.md) · [Member guide](docs/member-guide.md) ·
[Bulk import](docs/import-guide.md)

## Known limitations
- Not yet run against a live Supabase, Vercel or Render account. Do the checks at the end of the deployment guide.
- Rate limits are held in memory per server process and rely on the proxy's client address.
- Bulk email runs inside the API process. If the server restarts, items stay "queued"; use **Resend**.
- "Sent" means the email provider accepted the message. There are no delivery or bounce webhooks.
- The private `documents` bucket is created but has no upload screen.
- API responses are built as explicit dictionaries, so `/docs` shows request schemas but few response schemas.
- Publishing an event does not notify members by itself; send an announcement from the overview page.
- Light theme only, by design.
