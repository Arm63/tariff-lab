"""The local API and the published snapshot share the same query."""
import sqlite3
from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parents[1] / "db"


def get_plans():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    try:
        for migration in sorted(MIGRATIONS.glob("*.sql")):
            db.executescript(migration.read_text(encoding="utf-8"))
        rows = db.execute("""
            SELECT id, name, name_hy, price_amd, data_gb, minutes, roaming_gb
            FROM plans ORDER BY price_amd, id
        """)
        return {"plans": [dict(row) for row in rows]}
    finally:
        db.close()
