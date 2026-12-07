from typing import Literal
from pydantic import BaseModel, Field


class AIRequest(BaseModel):
    prompt: str = Field(min_length=2, max_length=2000)
    system_prompt: str = "You are a helpful AI assistant."
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


class TranslateRequest(BaseModel):
    text: str = Field(max_length=2000)
    target_language: str = Field(max_length=50, examples=["English"])


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, examples=["alex_1"])
    message: str = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


class RawRequest(BaseModel):
    text: str = Field(min_length=5)


class FeedbackAnalysis(BaseModel):
    sentiment: Literal["positive", "neutral", "negative"]
    urgency_score: int = Field(ge=1, le=10)
    main_issue: str
    suggested_reply: str


class VacancyInfo(BaseModel):
    job_title: str
    company: str | None = None
    salary_usd: int | None = None
    is_remote: bool
    skills: list[str]


class ActionItem(BaseModel):
    task: str
    assignee: str | None = None


class MeetingNotes(BaseModel):
    summary: str
    action_items: list[ActionItem]