"""Initial schema, indexes and row level security.

The SQL files are frozen as of this revision: make later changes in a new revision.
"""
from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

ROOT = Path(__file__).resolve().parents[2]


def upgrade():
    cursor = op.get_bind().connection.cursor()
    for name in ("schema.sql", "indexes.sql", "policies.sql"):
        cursor.execute((ROOT / name).read_text(encoding="utf-8"))


def downgrade():
    raise RuntimeError("Downgrading the initial schema would destroy data. Restore from a backup instead.")
