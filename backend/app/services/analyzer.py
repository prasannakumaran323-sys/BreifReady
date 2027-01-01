import json, os, re
from uuid import uuid4
from google import genai
from app.schemas import AnalysisResult

SYSTEM_PROMPT = """
You are BriefReady, a careful project requirement analyst.
Analyze the user's project request without inventing facts.

Classify extracted requirements:
CONFIRMED: directly and explicitly stated.
UNCLEAR: stated but vague, ambiguous, subjective or incomplete.
MISSING: a relevant requirement area not supplied in the request.

Use source sentences from the original request. Every non-missing requirement
must cite an exact source sentence as source_quote and its sentence ID.
Never create a quotation. If no exact source exists, use null.
A quote match proves textual presence, not correct interpretation.
Generate useful clarification questions for unclear and missing areas.
Prioritize blockers HIGH, important details MEDIUM, preferences LOW.
Identify possible contradictions only when two statements actually conflict.
Identify potential risks from unresolved gaps, not as certain outcomes.
Keep the user's meaning. Do not approve the brief.
Return one JSON object with these keys:
project_title, project_objective, target_users, requirements,
clarification_questions, missing_information, possible_contradictions,
project_risks.
requirements items have: id, requirement_text, category, classification,
explanation, source_sentence_id, source_quote.
clarification_questions items have: id, question, priority, reason,
related_requirement_id.
project_risks items have: risk, priority, cause.
"""

def split_sentences(text):
    parts = re.split(r'(?<=[.!?])\s+|\n+', text.strip())
    return [{"id": f"S{i+1:03d}", "text": p.strip()} for i, p in enumerate(parts) if p.strip()]

def detect_demo_contradictions(sentences):
    """Basic keyword-based potential contradiction checks (not semantic analysis)."""
    contradictions = []
    lowered = [(s["id"], s["text"], s["text"].lower()) for s in sentences]

    offline = [s for s in lowered if any(k in s[2] for k in ["completely offline", "offline", "no internet", "zero internet"])]
    online = [s for s in lowered if any(k in s[2] for k in ["cloud", "live stream", "stream live", "streaming", "real time", "real-time", "online"])]
    if offline and online:
        s1, s2 = offline[0], online[0]
        if s1[0] != s2[0] or ("offline" in s1[2] and ("cloud" in s2[2] or "stream" in s2[2] or "online" in s2[2])):
            contradictions.append(
                f"Potential contradiction (rule-based check): '{s1[1]}' ({s1[0]}) vs '{s2[1]}' ({s2[0]}) — Offline/no-internet requirements may conflict with cloud-based or live online functionality."
            )

    zero_budget = [s for s in lowered if any(k in s[2] for k in ["$0", "zero budget", "no budget", "free budget"])]
    costly_scope = [s for s in lowered if any(k in s[2] for k in ["hire", "senior engineer", "engineers", "dedicated team", "agency"])]
    if zero_budget and costly_scope:
        s1, s2 = zero_budget[0], costly_scope[0]
        contradictions.append(
            f"Potential contradiction (rule-based check): '{s1[1]}' ({s1[0]}) vs '{s2[1]}' ({s2[0]}) — A zero-budget constraint may conflict with hiring staff or engineering resources."
        )

    deadline_matches = []
    for sid, text, low in lowered:
        if any(k in low for k in ["deadline", "deliver", "launch", "ready in", "build in", "within ", "by ", " in "]):
            matches = re.findall(r'\b\d+\s+(?:day|days|week|weeks|month|months|year|years)\b', low)
            for m in matches:
                deadline_matches.append((sid, text, m))
    unique_deadlines = list({m[2] for m in deadline_matches})
    if len(unique_deadlines) >= 2:
        d1, d2 = deadline_matches[0], next(m for m in deadline_matches if m[2] != deadline_matches[0][2])
        contradictions.append(
            f"Potential contradiction (rule-based check): '{d1[1]}' ({d1[0]}) vs '{d2[1]}' ({d2[0]}) — Two different delivery timeframes ({d1[2]} vs {d2[2]}) were detected."
        )

    return contradictions

def demo_analysis(text):
    sentences = split_sentences(text)
    reqs = []
    for i, s in enumerate(sentences):
        low = s["text"].lower()
        vague = any(re.search(rf'\b{re.escape(w)}\b', low) for w in ["soon", "simple", "fast", "easy", "affordable", "user-friendly", "secure"])
        reqs.append({
            "id": f"REQ{i+1:03d}",
            "requirement_text": s["text"],
            "category": "General requirement",
            "classification": "UNCLEAR" if vague else "CONFIRMED",
            "explanation": "Contains wording that needs a measurable definition." if vague else "Explicitly stated in the original request.",
            "source_sentence_id": s["id"],
            "source_quote": s["text"]
        })

    missing_items = [
        ("Budget", "No budget range or cost constraint was specified in the request."),
        ("Delivery deadline", "No target launch date or delivery timeline was specified in the request."),
        ("User roles and permissions", "No user roles, access levels, or permission boundaries were specified in the request."),
    ]
    next_idx = len(reqs) + 1
    for label, explanation in missing_items:
        reqs.append({
            "id": f"REQ{next_idx:03d}",
            "requirement_text": f"Missing: {label}",
            "category": "Missing information",
            "classification": "MISSING",
            "explanation": explanation,
            "source_sentence_id": None,
            "source_quote": None
        })
        next_idx += 1

    contradictions = detect_demo_contradictions(sentences)

    questions = []
    if any(r["classification"] == "UNCLEAR" for r in reqs):
        questions.append({"id":"Q001","question":"Can you define the vague terms using measurable expectations?","priority":"HIGH","reason":"Vague wording can lead to different interpretations.","related_requirement_id":None})
    for i, item in enumerate(["What is the target budget?","What is the expected delivery date?","Are there specific user roles or access permissions?"]):
        questions.append({"id":f"Q{i+2:03d}","question":item,"priority":"MEDIUM" if i == 2 else "HIGH","reason":"This information is not explicit in the supplied request.","related_requirement_id":None})

    risks = [
        {"risk":"Scope or schedule disagreement","priority":"HIGH","cause":"Budget and deadline are not yet confirmed."}
    ]
    if contradictions:
        risks.append({"risk":"Conflicting project constraints","priority":"HIGH","cause":"Potential contradictions were detected by rule-based checks. Human review is required."})

    first_sentence = sentences[0]["text"].rstrip(".") if sentences else "Project request"
    short_title = first_sentence if len(first_sentence) <= 64 else first_sentence[:61].rstrip() + "..."
    objective = f"{first_sentence}."

    return {
        "project_title": short_title,
        "project_objective": objective,
        "target_users":[],
        "requirements":reqs,
        "clarification_questions":questions,
        "missing_information":[m[0] for m in missing_items],
        "possible_contradictions":contradictions,
        "project_risks":risks
    }

def analyze_request(text):
    sentences = split_sentences(text)
    api_key = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    mode = "DEMO_RULES"
    if api_key:
        client = genai.Client(api_key=api_key)
        model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
        prompt = SYSTEM_PROMPT + "\n\nORIGINAL REQUEST:\n" + text + "\n\nSOURCE SENTENCES:\n" + json.dumps(sentences, ensure_ascii=False)
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config={"response_mime_type":"application/json"}
        )
        raw = json.loads(response.text)
        mode = "GEMINI_AI"
    else:
        raw = demo_analysis(text)

    sentence_map = {s["id"]: s["text"] for s in sentences}
    cleaned = []
    for index, item in enumerate(raw.get("requirements", [])):
        sid = item.get("source_sentence_id")
        quote = item.get("source_quote")
        if sid in sentence_map and quote and quote in sentence_map[sid]:
            status = "VERIFIED"
        elif not quote:
            status = "NO_SOURCE"
            sid = None
        else:
            status = "QUOTE_MISMATCH"
            sid = None
        classification = item.get("classification", "UNCLEAR")
        if status == "QUOTE_MISMATCH" and classification == "CONFIRMED":
            classification = "UNCLEAR"
        cleaned.append({
            "id": item.get("id") or f"REQ{index+1:03d}",
            "requirement_text": item.get("requirement_text", ""),
            "category": item.get("category", "General"),
            "classification": classification,
            "explanation": item.get("explanation", ""),
            "source_sentence_id": sid,
            "source_quote": quote if status == "VERIFIED" else None,
            "evidence_status": status
        })
    raw_contradictions = raw.get("possible_contradictions") or []
    norm_contradictions = []
    for item in raw_contradictions:
        if isinstance(item, str) and item.strip():
            norm_contradictions.append(item.strip())
        elif isinstance(item, dict):
            text_val = item.get("contradiction") or item.get("description") or item.get("summary") or item.get("issue") or ""
            detail_val = item.get("explanation") or item.get("reason") or item.get("details") or ""
            combined = f"{text_val} — {detail_val}".strip(" —") if (text_val and detail_val) else (str(text_val or detail_val).strip())
            if combined:
                norm_contradictions.append(combined)
            else:
                norm_contradictions.append(json.dumps(item, ensure_ascii=False))
    raw["possible_contradictions"] = norm_contradictions

    raw["requirements"] = cleaned
    raw["source_sentences"] = sentences
    raw["mode"] = mode

    total = len(cleaned)
    confirmed_n = sum(1 for r in cleaned if r["classification"] == "CONFIRMED")
    unclear_n = sum(1 for r in cleaned if r["classification"] == "UNCLEAR")
    missing_n = sum(1 for r in cleaned if r["classification"] == "MISSING")
    verified_n = sum(1 for r in cleaned if r["evidence_status"] == "VERIFIED")
    contradictions_n = len(raw.get("possible_contradictions", []))
    non_missing = confirmed_n + unclear_n
    completeness = round((confirmed_n / total) * 100) if total else 0
    evidence_coverage = round((verified_n / non_missing) * 100) if non_missing else 0
    penalty = (unclear_n * 8) + (missing_n * 10) + (contradictions_n * 15)
    overall = max(0, min(100, round((completeness * 0.6 + evidence_coverage * 0.4) - (penalty * 0.25))))
    raw["integrity"] = {
        "overall_score": overall,
        "completeness_pct": completeness,
        "evidence_coverage_pct": evidence_coverage,
        "confirmed_count": confirmed_n,
        "unclear_count": unclear_n,
        "missing_count": missing_n,
        "contradiction_count": contradictions_n,
        "verified_evidence_count": verified_n,
        "methodology": "Deterministic heuristic combining confirmed ratio (60%), verified evidence coverage (40%), and penalties for unclear/missing/conflicting items. Not a predictive project-success metric."
    }
    return AnalysisResult.model_validate(raw).model_dump()
