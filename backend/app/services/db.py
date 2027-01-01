import json
import os
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

DB_PATH = os.getenv("BRIEFREADY_DB_PATH", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "briefready.db"))


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                request_text TEXT NOT NULL,
                mode TEXT NOT NULL,
                analysis_json TEXT NOT NULL,
                answers_json TEXT NOT NULL DEFAULT '{}',
                brief_generated TEXT NOT NULL DEFAULT '',
                brief_edited TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS images (
                id TEXT PRIMARY KEY,
                project_id TEXT,
                prompt TEXT NOT NULL,
                image_url TEXT NOT NULL,
                provider TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
            )
            """
        )
        conn.commit()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_project(request_text: str, analysis: dict) -> dict:
    init_db()
    pid = f"PRJ-{uuid4().hex[:8].upper()}"
    now = _now()
    title = analysis.get("project_title") or "Untitled project"
    mode = analysis.get("mode") or "DEMO_RULES"
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO projects (id, title, request_text, mode, analysis_json, answers_json, brief_generated, brief_edited, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, '{}', '', '', ?, ?)
            """,
            (pid, title, request_text, mode, json.dumps(analysis), now, now),
        )
        conn.commit()
    return get_project(pid)


def list_projects() -> list[dict]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, title, mode, created_at, updated_at, analysis_json FROM projects ORDER BY updated_at DESC"
        ).fetchall()
    result = []
    for row in rows:
        analysis = json.loads(row["analysis_json"])
        reqs = analysis.get("requirements", [])
        result.append({
            "id": row["id"],
            "title": row["title"],
            "mode": row["mode"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "counts": {
                "total": len(reqs),
                "confirmed": sum(1 for r in reqs if r.get("classification") == "CONFIRMED"),
                "unclear": sum(1 for r in reqs if r.get("classification") == "UNCLEAR"),
                "missing": sum(1 for r in reqs if r.get("classification") == "MISSING"),
            },
        })
    return result


def get_project(project_id: str) -> dict | None:
    init_db()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not row:
        return None
    return {
        "id": row["id"],
        "title": row["title"],
        "request_text": row["request_text"],
        "mode": row["mode"],
        "analysis": json.loads(row["analysis_json"]),
        "answers": json.loads(row["answers_json"]),
        "brief_generated": row["brief_generated"],
        "brief_edited": row["brief_edited"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def update_project_answers(project_id: str, answers: dict) -> dict | None:
    init_db()
    now = _now()
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE projects SET answers_json = ?, updated_at = ? WHERE id = ?",
            (json.dumps(answers), now, project_id),
        )
        conn.commit()
    return get_project(project_id) if cur.rowcount else None


def update_project_brief(project_id: str, brief_generated: str | None = None, brief_edited: str | None = None) -> dict | None:
    init_db()
    current = get_project(project_id)
    if not current:
        return None
    gen = current["brief_generated"] if brief_generated is None else brief_generated
    edt = current["brief_edited"] if brief_edited is None else brief_edited
    with _connect() as conn:
        conn.execute(
            "UPDATE projects SET brief_generated = ?, brief_edited = ?, updated_at = ? WHERE id = ?",
            (gen, edt, _now(), project_id),
        )
        conn.commit()
    return get_project(project_id)


def delete_project(project_id: str) -> bool:
    init_db()
    with _connect() as conn:
        cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()
    return cur.rowcount > 0


def save_image(prompt: str, image_url: str, provider: str, project_id: str | None = None) -> dict:
    init_db()
    iid = f"IMG-{uuid4().hex[:8].upper()}"
    now = _now()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO images (id, project_id, prompt, image_url, provider, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (iid, project_id, prompt, image_url, provider, now),
        )
        conn.commit()
    return {
        "id": iid,
        "project_id": project_id,
        "prompt": prompt,
        "image_url": image_url,
        "provider": provider,
        "created_at": now,
    }


def list_images(project_id: str | None = None) -> list[dict]:
    init_db()
    with _connect() as conn:
        if project_id:
            rows = conn.execute(
                "SELECT * FROM images WHERE project_id = ? ORDER BY created_at DESC",
                (project_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM images ORDER BY created_at DESC LIMIT 30").fetchall()
    return [dict(r) for r in rows]
