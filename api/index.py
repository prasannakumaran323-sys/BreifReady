import os
import sys
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
DIST = os.path.join(ROOT, "frontend", "dist")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

# Use writable /tmp for SQLite on Vercel serverless filesystem
os.environ.setdefault("BRIEFREADY_DB_PATH", "/tmp/briefready.db")

from app.main import app  # noqa: E402

# Replace FastAPI root JSON health route with SPA index.html on unified Vercel deploy
app.router.routes = [r for r in app.router.routes if getattr(r, "path", None) != "/"]

if os.path.isdir(os.path.join(DIST, "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join(DIST, "assets")), name="assets")
if os.path.isdir(os.path.join(DIST, "brand")):
    app.mount("/brand", StaticFiles(directory=os.path.join(DIST, "brand")), name="brand")


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    target = os.path.join(DIST, full_path)
    if full_path and os.path.isfile(target):
        return FileResponse(target)
    index_file = os.path.join(DIST, "index.html")
    if os.path.isfile(index_file):
        return FileResponse(index_file)
    return {"name": "BriefReady API", "status": "running"}
