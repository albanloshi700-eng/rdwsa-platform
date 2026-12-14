"""Run the whole application locally with demo data and no Supabase account.

    cd backend
    createdb rdwsa_demo
    python -m devtools.local_demo postgresql://USER:PASSWORD@localhost:5432/rdwsa_demo

Website http://localhost:5500   API docs http://localhost:8000/docs
"""
import os
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else os.getenv("DEMO_DATABASE_URL", "")
    name = url.rsplit("/", 1)[-1]
    if not ("localhost" in url or "127.0.0.1" in url) or not ("demo" in name or "dev" in name):
        raise SystemExit("Give a LOCAL database whose name contains 'demo' or 'dev'.")
    os.environ.update(
        APP_ENV="development", DATABASE_URL=url, SUPABASE_URL="http://localhost:54321",
        SUPABASE_ANON_KEY="local-anon", SUPABASE_SERVICE_ROLE_KEY="local-service",
        SUPABASE_JWT_SECRET="local-demo-secret-only-for-this-machine-0001",
        INVITATION_PEPPER="local-demo-pepper-only-for-this-machine-0001", EMAIL_PROVIDER="file",
        FRONTEND_URL="http://localhost:5500", CORS_ORIGINS="http://localhost:5500,http://127.0.0.1:5500")
    sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "database" / "seed_data")]

    import uvicorn
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    from app.database import get_engine
    with get_engine().begin() as c:
        c.connection.cursor().execute((ROOT / "database" / "local_supabase_shim.sql").read_text())
    command.upgrade(Config(str(ROOT / "backend" / "alembic.ini")), "head")

    from dev_seed import PASSWORD, seed
    seed()

    from app.main import app
    from devtools.mock_supabase import app as mock
    from devtools.serve_frontend import FRONTEND, Handler

    web = ThreadingHTTPServer(("127.0.0.1", 5500), partial(Handler, directory=str(FRONTEND)))
    threading.Thread(target=web.serve_forever, daemon=True).start()
    threading.Thread(target=uvicorn.Server(uvicorn.Config(mock, port=54321, log_level="warning")).run,
                     daemon=True).start()
    print(f"\nWebsite:  http://localhost:5500\nAdmin:    admin@example.com / {PASSWORD}"
          f"\nMember:   member1@example.com / {PASSWORD}\nEmails are written to backend/dev_outbox/\n")
    uvicorn.run(app, port=8000, log_level="warning")


if __name__ == "__main__":
    main()
