# BriefReady

**Clarify, don't assume.**

BriefReady turns rough, unstructured client requests into reviewable project briefs. It separates **Confirmed**, **Unclear**, and **Missing** requirements, links each statement to exact source sentences, flags potential contradictions and risks, captures clarification answers, and exports an editable Markdown or PDF brief.

Built by **GenZCoderz** at **Chennai Institute of Technology**.

---

## Why BriefReady

Most software delays start with vague client messages like *"build a simple app, make it fast, need it soon"*. BriefReady surfaces uncertainty before engineering begins instead of silently guessing.

- **Evidence-linked extraction:** Every non-missing requirement references an exact source sentence ID (`S001`, `S002`, etc.) verified by substring match.
- **Confirmed / Unclear / Missing classification:** Clear status separation with manual override and live filtering.
- **Contradiction and risk checks:** Flags conflicting constraints (such as offline requirements paired with cloud streaming, zero budget with hiring plans, or conflicting deadlines) as potential issues for human review.
- **Prioritized clarification questions:** High/Medium/Low questions with answers stored separately as `USER_PROVIDED` data.
- **Editable project brief:** Generates a structured Markdown draft incorporating user answers, persists manual edits in the browser, warns before overwriting edits on regenerate, and exports as `.md` or Print/PDF.
- **Saved workspace history:** Local SQLite database (`backend/briefready.db`) stores past analyses so you can reopen or remove projects anytime.
- **Free concept image generation:** Uses Pollinations.ai (no API key required) to generate visual concept mockups from project prompts.
- **Honest AI mode indicator:** Top header always shows `Rule-based Demo Mode` (`DEMO_RULES`) or `Gemini AI Mode` (`GEMINI_AI`).

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS, Lucide Icons |
| Backend | FastAPI, Pydantic, Python 3.11 |
| Database | SQLite (`sqlite3`, zero setup) |
| AI Text | Google Gemini (`google-genai` SDK) + rule-based fallback |
| AI Images | Pollinations.ai (free, zero-key public endpoint) |
| Tests | Pytest + FastAPI `TestClient` |

---

## Quick Start

### 1. Backend (FastAPI)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --only-binary=cryptography -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

- API health check: http://localhost:8000
- Interactive docs: http://localhost:8000/docs

### 2. Frontend (React + Vite)

Open a second terminal:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev -- --port 5173
```

- Open http://localhost:5173

---

## Environment Variables

Configure only inside `backend/.env` (never commit secrets or put API keys in frontend files).

```env
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
GROQ_API_KEY=
CF_ACCOUNT_ID=
CF_API_TOKEN=
FRONTEND_ORIGIN=http://localhost:5173
```

Leaving `GEMINI_API_KEY` blank runs BriefReady cleanly in **Rule-based Demo Mode**.

---

## Key Endpoints

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/` | Health check and version |
| `POST` | `/api/analyze` | Analyze a project request and save to SQLite |
| `POST` | `/api/questions/answer` | Validate and label a user-provided answer |
| `POST` | `/api/brief/generate` | Generate Markdown brief from analysis and answers |
| `POST` | `/api/export` | Return downloadable Markdown payload |
| `GET` | `/api/projects` | List saved workspaces from SQLite |
| `GET` | `/api/projects/{id}` | Reopen a saved workspace |
| `POST` | `/api/projects/{id}/answers` | Persist answers for a saved workspace |
| `POST` | `/api/projects/{id}/brief` | Persist generated/edited brief for a workspace |
| `DELETE` | `/api/projects/{id}` | Delete a saved workspace |
| `POST` | `/api/images/generate` | Generate a free Pollinations.ai concept image |
| `GET` | `/api/images` | List saved concept image metadata |

---

## Repository Map

- `backend/app/main.py` : FastAPI routes and CORS setup
- `backend/app/schemas.py` : Pydantic request and response models
- `backend/app/services/analyzer.py` : Sentence splitting, quote verification, Gemini integration, demo rules, contradiction detection
- `backend/app/services/brief.py` : Markdown brief builder
- `backend/app/services/db.py` : SQLite project and image persistence
- `backend/app/services/images.py` : Free Pollinations.ai image URL builder
- `backend/tests/test_analyzer.py` : Automated pytest suite (8 tests)
- `frontend/src/App.jsx` : Main React workspace and floating bottom navigation dock
- `frontend/src/style.css` : Obsidian Aurora design tokens and responsive layout
- `frontend/public/brand/` : Brand logo and vector marks

---

## Testing & Build

Backend tests:

```bash
cd backend
.venv/bin/pytest -v
```

Frontend production build:

```bash
cd frontend
npm run build
```

---

## Team

- **Ian Shogan T S** : Team lead, architecture, GitHub integration, QA and deployment
- **K Prasanna Venkatesh** : Frontend, dashboard, evidence viewer and brief editor
- **K Praveenkanth** : FastAPI, validation, API integration and export
- **Ezra Samuel H** : AI prompt, requirement analysis, classification and test cases

---

## Limitations

- Demo mode uses keyword and regex checks, not full semantic reasoning. Configure `GEMINI_API_KEY` in `backend/.env` for live AI analysis.
- Quote verification checks exact textual presence, not semantic interpretation. Human review is always required before approving a brief.
- There is no user authentication yet; intended for local, prototype, and single-team workflows.
