"""Pydantic schemas for hiring requests, market briefs and API contracts.

Structured output is produced through these models - never by parsing
free-form LLM text.
"""

from datetime import datetime
from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class HiringRequest(BaseModel):
    """Incoming hiring request from a recruiter."""
    model_config = ConfigDict(json_schema_extra={"example": {
        "role": "Python Developer",
        "location": "Hyderabad",
        "experience": "2-4 years",
        "work_mode": "hybrid",
        "currency": "INR",
        "target_count": 50,
    }})

    role: str = Field(..., description="Job role to hire for")
    location: str = Field(..., description="Job location (city or region)")
    experience: Optional[str] = Field(default=None, description="Experience level")
    work_mode: Optional[str] = Field(default=None, description="remote / hybrid / on-site")
    currency: Optional[str] = Field(default="INR", description="Target salary currency")
    target_count: Optional[int] = Field(default=50, ge=1, le=500, description="Target number of postings")


class SearchPlan(BaseModel):
    """Draft search plan produced by the planner node."""
    title_variants: List[str] = Field(..., description="Alternative job titles to search")
    location: str = Field(..., description="Location filter")
    date_range: str = Field(..., description="How recent postings should be")
    target_count: int = Field(..., description="Target number of postings")
    work_mode: Optional[str] = Field(default=None)
    experience: Optional[str] = Field(default=None)


class SalaryStats(BaseModel):
    """Deterministic compensation statistics (computed with NumPy, not the LLM)."""
    median: Optional[float] = None
    q1: Optional[float] = None  # 25th percentile
    q3: Optional[float] = None  # 75th percentile (middle 50% = q1..q3)
    currency: str
    disclosure_share: float = Field(..., description="Share of postings that disclose pay (0..1)")
    posting_count_with_salary: int = 0


class SkillStat(BaseModel):
    """Normalized skill with frequency."""
    name: str
    count: int
    share: float = Field(..., description="Share of postings requesting this skill (0..1)")


class DemandAnalysis(BaseModel):
    relevant_posting_count: int
    recent_posting_count: int = Field(..., description="Postings from the last 30 days")
    top_employers: List[Dict[str, Any]] = Field(default_factory=list)


class MarketAnalysis(BaseModel):
    demand: DemandAnalysis
    compensation: SalaryStats
    skills: List[SkillStat]


class ReportInsight(BaseModel):
    """A single insight with confidence tag and evidence."""
    text: str
    confidence: Literal["High", "Medium", "Low"]
    posting_count: int


class MarketBrief(BaseModel):
    """The structured market brief - JSON and Markdown are generated from this."""
    model_config = ConfigDict(json_schema_extra={"example": {
        "role": "Python Developer",
        "location": "Hyderabad",
        "summary": "...",
        "insights": [],
        "recommendations": {},
        "hiring_outlook": "Competitive",
        "outlook_reason": "...",
        "run_notes": {},
        "confidence": "Medium",
        "generated_at": "...",
    }})

    role: str
    location: str
    summary: str = Field(..., description="2-3 sentences on the market for this role and location")
    insights: List[ReportInsight] = Field(..., description="Findings, each with confidence + posting count")
    recommendations: Dict[str, Any] = Field(..., description="Suggested title, salary band, top skills")
    hiring_outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    outlook_reason: str = Field(..., description="One-line reason for the outlook")
    run_notes: Dict[str, Any] = Field(..., description="Questions, answers, postings analysed, assumptions")
    confidence: Literal["High", "Medium", "Low"]
    generated_at: datetime
    market_analysis: Dict[str, Any] = Field(default_factory=dict)


class SearchRun(BaseModel):
    """A persisted search run."""
    run_id: str
    status: str
    request: HiringRequest
    created_at: datetime
    updated_at: Optional[datetime] = None
    brief: Optional[MarketBrief] = None
    questions: Optional[List[str]] = None
    answers: Optional[Dict[str, str]] = None
