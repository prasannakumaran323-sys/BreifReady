from fastapi.testclient import TestClient
from app.main import app
from app.services import analyzer
from app.services.analyzer import split_sentences, demo_analysis, analyze_request

client = TestClient(app)

FOOD_DELIVERY = (
    "I want to build a food delivery application where customers can order food from restaurants. "
    "It should have a simple interface and allow users to track their orders. "
    "I need the application soon. It should work on mobile devices. "
    "The payment system should be secure."
)

CONTRADICTORY = (
    "The app must work completely offline with zero internet connection. "
    "Users must stream live 4K video from cloud servers in real time. "
    "The budget is strictly $0. "
    "We need to hire three senior engineers to build it in 2 days. "
    "The final launch deadline is in 6 months."
)

MINIMAL = "Create a modern inventory tool for a small bakery shop."


def test_split_sentences_assigns_stable_ids():
    result = split_sentences("Build an app. It must work on mobile.")
    assert [x["id"] for x in result] == ["S001", "S002"]


def test_demo_analysis_contains_exact_source_quotes_and_missing_items():
    text = "Build a simple app. Users can search products."
    result = demo_analysis(text)
    confirmed_or_unclear = [r for r in result["requirements"] if r["classification"] != "MISSING"]
    missing = [r for r in result["requirements"] if r["classification"] == "MISSING"]
    assert len(confirmed_or_unclear) == 2
    assert len(missing) == 3
    for req in confirmed_or_unclear:
        assert req["source_quote"] in text
    for req in missing:
        assert req["source_quote"] is None


def test_analyze_endpoint_food_delivery():
    resp = client.post("/api/analyze", json={"request_text": FOOD_DELIVERY})
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "DEMO_RULES"
    classes = [r["classification"] for r in data["requirements"]]
    assert "CONFIRMED" in classes
    assert "UNCLEAR" in classes
    assert "MISSING" in classes
    verified = [r for r in data["requirements"] if r["evidence_status"] == "VERIFIED"]
    assert len(verified) == 5
    for r in verified:
        assert r["source_quote"] in FOOD_DELIVERY


def test_analyze_endpoint_detects_contradictions():
    resp = client.post("/api/analyze", json={"request_text": CONTRADICTORY})
    assert resp.status_code == 200
    data = resp.json()
    contradictions = data["possible_contradictions"]
    assert len(contradictions) >= 3
    joined = " ".join(contradictions).lower()
    assert "offline" in joined and "cloud" in joined or "online" in joined
    assert "zero-budget" in joined or "budget" in joined
    assert "2 days" in joined and "6 months" in joined


def test_analyze_endpoint_minimal_request():
    resp = client.post("/api/analyze", json={"request_text": MINIMAL})
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "DEMO_RULES"
    missing = [r for r in data["requirements"] if r["classification"] == "MISSING"]
    assert len(missing) == 3


def test_quote_mismatch_downgrades_confirmed_to_unclear(monkeypatch):
    def fake_demo(text):
        return {
            "project_title": "Test",
            "project_objective": "Test objective",
            "target_users": [],
            "requirements": [
                {
                    "id": "REQ001",
                    "requirement_text": "Fake quote req",
                    "category": "General",
                    "classification": "CONFIRMED",
                    "explanation": "Should downgrade",
                    "source_sentence_id": "S001",
                    "source_quote": "THIS QUOTE IS NOT IN THE TEXT",
                }
            ],
            "clarification_questions": [],
            "missing_information": [],
            "possible_contradictions": [],
            "project_risks": [],
        }

    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr(analyzer, "demo_analysis", fake_demo)
    result = analyze_request("Build a web dashboard for tracking store inventory accurately.")
    req = result["requirements"][0]
    assert req["evidence_status"] == "QUOTE_MISMATCH"
    assert req["classification"] == "UNCLEAR"
    assert req["source_quote"] is None


def test_answer_endpoint_returns_user_provided():
    resp = client.post(
        "/api/questions/answer",
        json={"question_id": "Q001", "answer": "Target launch in 6 weeks."},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["question_id"] == "Q001"
    assert data["source_type"] == "USER_PROVIDED"
    assert data["answer"] == "Target launch in 6 weeks."


def test_brief_generate_and_export_include_answers():
    analysis = client.post("/api/analyze", json={"request_text": FOOD_DELIVERY}).json()
    answers = {"Q001": "Simple means 3-click checkout.", "Q002": "$12,000 USD"}

    brief_resp = client.post("/api/brief/generate", json={"analysis": analysis, "answers": answers})
    assert brief_resp.status_code == 200
    md = brief_resp.json()["markdown"]
    assert answers["Q001"] in md
    assert answers["Q002"] in md
    assert "### Missing" in md

    export_resp = client.post("/api/export", json={"analysis": analysis, "answers": answers})
    assert export_resp.status_code == 200
    exp = export_resp.json()
    assert exp["filename"] == "briefready-project-brief.md"
    assert exp["markdown"] == md
