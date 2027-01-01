import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.schemas import (
    AnalyzeRequest,
    AnalysisResult,
    AnswerRequest,
    BriefRequest,
    ImageGenerateRequest,
    ProjectAnswersUpdate,
    ProjectBriefUpdate,
)
from app.services.analyzer import analyze_request
from app.services.brief import make_brief
from app.services.db import (
    delete_project,
    get_project,
    init_db,
    list_images,
    list_projects,
    save_image,
    save_project,
    update_project_answers,
    update_project_brief,
)
from app.services.images import generate_cloudflare_image

load_dotenv()
init_db()
app = FastAPI(title="BriefReady API", version="0.2.0")

origins = [o.strip() for o in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/")
def health():
    return {"name": "BriefReady API", "status": "running", "version": "0.3.0"}


@app.get("/api/health")
def api_health():
    db_ok = True
    try:
        list_projects()
    except Exception:
        db_ok = False
    raw_key = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    ai_configured = bool(raw_key)
    cf_account_set = bool((os.getenv("CLOUDFLARE_ACCOUNT_ID") or os.getenv("CF_ACCOUNT_ID") or "").strip())
    cf_token_set = bool((os.getenv("CLOUDFLARE_API_TOKEN") or os.getenv("CF_API_TOKEN") or "").strip())
    return {
        "status": "ok" if db_ok else "degraded",
        "version": "0.3.0",
        "database": "connected" if db_ok else "error",
        "ai_provider": "GEMINI_AI" if ai_configured else "DEMO_RULES",
        "ai_configured": ai_configured,
        "gemini_model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite",
        "cloudflare_account_id_set": cf_account_set,
        "cloudflare_api_token_set": cf_token_set,
        "cloudflare_configured": cf_account_set and cf_token_set,
    }


@app.post("/api/analyze", response_model=AnalysisResult)
def analyze(payload: AnalyzeRequest):
    if len(payload.request_text.strip()) < 30:
        raise HTTPException(
            status_code=422,
            detail="Please enter a more detailed project request (at least 30 characters).",
        )
    if len(payload.request_text) > 12000:
        raise HTTPException(
            status_code=413,
            detail="Request is too long. Please keep it under 12,000 characters.",
        )
    try:
        result = analyze_request(payload.request_text)
        save_project(payload.request_text, result)
        return result
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Analysis failed: {str(exc)[:250]}")


@app.post("/api/questions/answer")
def answer(payload: AnswerRequest):
    if not payload.answer.strip():
        raise HTTPException(status_code=422, detail="Please enter an answer.")
    return {
        "question_id": payload.question_id,
        "answer": payload.answer.strip(),
        "source_type": "USER_PROVIDED",
        "message": "Answer saved in this response. It is separate from the original request.",
    }


@app.post("/api/brief/generate")
def generate_brief(payload: BriefRequest):
    return make_brief(payload.analysis, payload.answers)


@app.post("/api/export")
def export_markdown(payload: BriefRequest):
    brief = make_brief(payload.analysis, payload.answers)
    return {"filename": "briefready-project-brief.md", "markdown": brief["markdown"]}


@app.get("/api/projects")
def get_projects():
    return {"projects": list_projects()}


@app.get("/api/projects/{project_id}")
def get_single_project(project_id: str):
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@app.post("/api/projects/{project_id}/answers")
def save_project_answers_endpoint(project_id: str, payload: ProjectAnswersUpdate):
    project = update_project_answers(project_id, payload.answers)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@app.post("/api/projects/{project_id}/brief")
def save_project_brief_endpoint(project_id: str, payload: ProjectBriefUpdate):
    project = update_project_brief(project_id, payload.brief_generated, payload.brief_edited)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@app.delete("/api/projects/{project_id}")
def remove_project(project_id: str):
    if not delete_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"deleted": True, "id": project_id}


@app.post("/api/images/generate")
def generate_image(payload: ImageGenerateRequest):
    try:
        img = generate_cloudflare_image(payload.prompt)
        saved = save_image(img["prompt"], img["image_url"], img["provider"], payload.project_id)
        return {**saved, "model": img["model"]}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/api/images")
def get_images(project_id: str | None = None):
    return {"images": list_images(project_id)}
