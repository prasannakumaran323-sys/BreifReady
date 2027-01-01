import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

# Use writable /tmp for SQLite on Vercel serverless filesystem
os.environ.setdefault("BRIEFREADY_DB_PATH", "/tmp/briefready.db")

from app.main import app  # noqa: E402,F401
