from pydantic import BaseModel, Field
from typing import Literal

Classification = Literal["CONFIRMED", "UNCLEAR", "MISSING"]
Priority = Literal["HIGH", "MEDIUM", "LOW"]

class AnalyzeRequest(BaseModel):
    request_text: str = Field(min_length=30, max_length=12000)

class Requirement(BaseModel):
    id: str
    requirement_text: str
    category: str
    classification: Classification
    explanation: str
    source_sentence_id: str | None = None
    source_quote: str | None = None
    evidence_status: Literal["VERIFIED", "NO_SOURCE", "QUOTE_MISMATCH"]

class ClarificationQuestion(BaseModel):
    id: str
    question: str
    priority: Priority
    reason: str
    related_requirement_id: str | None = None

class AnalysisResult(BaseModel):
    project_title: str
    project_objective: str
    target_users: list[str]
    requirements: list[Requirement]
    clarification_questions: list[ClarificationQuestion]
    missing_information: list[str]
    possible_contradictions: list[str]
    project_risks: list[dict]
    source_sentences: list[dict]
    mode: str
    integrity: dict | None = None

class AnswerRequest(BaseModel):
    question_id: str
    answer: str

class BriefRequest(BaseModel):
    analysis: AnalysisResult
    answers: dict[str, str] = {}

class ProjectAnswersUpdate(BaseModel):
    answers: dict[str, str] = {}

class ProjectBriefUpdate(BaseModel):
    brief_generated: str | None = None
    brief_edited: str | None = None

class ImageGenerateRequest(BaseModel):
    prompt: str = Field(min_length=5, max_length=600)
    project_id: str | None = None
    width: int = Field(default=1024, ge=256, le=1280)
    height: int = Field(default=640, ge=256, le=1280)
