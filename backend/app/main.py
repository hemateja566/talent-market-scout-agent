"""FastAPI application for the Talent Market Scout Agent.

Endpoints:
  POST   /search                      - start a new search run
  POST   /search/{run_id}/resume      - resume a paused run with answers
  GET    /search/{run_id}/status      - get run status
  GET    /search/{run_id}/report      - get the final brief (JSON + Markdown)
  GET    /health                      - health check
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from langgraph.types import Command
from app.state import TalentScoutState
from app.graph import graph
from app.config import settings
from app.schemas import HiringRequest, MarketBrief


app = FastAPI(title="Talent Market Scout Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory store of run metadata (dev). Production: database.
RUNS: Dict[str, Dict[str, Any]] = {}


class StartSearchRequest(BaseModel):
    role: str
    location: str
    experience: Optional[str] = None
    work_mode: Optional[str] = None
    currency: Optional[str] = "INR"
    target_count: Optional[int] = 50


class ResumeRequest(BaseModel):
    answers: Dict[str, str]


class SearchResponse(BaseModel):
    run_id: str
    status: str
    awaiting_user_input: bool
    questions: Optional[list] = None
    message: str


@app.get("/health")
def health():
    return {"status": "ok", "provider": settings.llm_provider, "adzuna_configured": bool(settings.adzuna_app_id)}


@app.post("/search", response_model=SearchResponse)
def start_search(req: StartSearchRequest):
    run_id = str(uuid.uuid4())
    thread_id = run_id

    state: TalentScoutState = {
        "role": req.role,
        "location": req.location,
        "experience": req.experience or "",
        "work_mode": req.work_mode or "",
        "currency": req.currency or "INR",
        "target_count": req.target_count or 50,
        "thread_id": thread_id,
        "clarification_questions": [],
        "user_answers": {},
        "search_plan": {},
        "postings": [],
        "unique_postings": [],
        "retry_count": 0,
        "search_status": "planning",
        "market_analysis": {},
        "final_report": {},
        "errors": [],
        "awaiting_user_input": False,
    }

    config = {"configurable": {"thread_id": thread_id}}

    try:
        result = graph.invoke(state, config=config)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Graph execution failed: {exc}")

    # LangGraph interrupt(): invoke() returns a dict containing "__interrupt__"
    # when the graph pauses. Detect it and surface the questions to the client.
    interrupts = result.get("__interrupt__") or []
    questions: Optional[list] = None
    awaiting = False
    if interrupts:
        awaiting = True
        first = interrupts[0]
        value = getattr(first, "value", None) or {}
        if isinstance(value, dict):
            questions = value.get("questions")

    state_snapshot = graph.get_state(config)
    status = result.get("search_status", "planning")
    RUNS[run_id] = {
        "run_id": run_id,
        "status": status,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "request": req.model_dump(),
        "thread_id": thread_id,
    }
    if result.get("final_report"):
        RUNS[run_id]["brief"] = result["final_report"]
        RUNS[run_id]["markdown"] = result.get("final_report_markdown", "")
    RUNS[run_id]["awaiting_user_input"] = awaiting
    RUNS[run_id]["questions"] = questions

    return SearchResponse(
        run_id=run_id,
        status=status,
        awaiting_user_input=awaiting,
        questions=questions,
        message=(
            "Please answer the clarification questions to continue."
            if awaiting else "Search started. Fetching postings..."
        ),
    )


@app.post("/search/{run_id}/resume")
def resume_search(run_id: str, req: ResumeRequest):
    if run_id not in RUNS:
        raise HTTPException(status_code=404, detail="Run not found")

    thread_id = RUNS[run_id]["thread_id"]
    config = {"configurable": {"thread_id": thread_id}}

    try:
        result = graph.invoke(Command(resume=req.answers), config=config)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Resume failed: {exc}")

    # Handle possible second interrupt (e.g. human approval pause)
    interrupts = result.get("__interrupt__") or []
    awaiting = bool(interrupts)
    questions: Optional[list] = None
    if interrupts:
        value = getattr(interrupts[0], "value", None) or {}
        if isinstance(value, dict):
            questions = value.get("questions")

    state_snapshot = graph.get_state(config)
    if not awaiting:
        awaiting = bool(state_snapshot.tasks)

    status = result.get("search_status", "done")
    RUNS[run_id]["status"] = status
    RUNS[run_id]["updated_at"] = datetime.now(timezone.utc).isoformat()
    if result.get("final_report"):
        RUNS[run_id]["brief"] = result["final_report"]
        RUNS[run_id]["markdown"] = result.get("final_report_markdown", "")
    RUNS[run_id]["awaiting_user_input"] = awaiting
    RUNS[run_id]["questions"] = questions

    return {
        "run_id": run_id,
        "status": status,
        "awaiting_user_input": awaiting,
        "questions": questions,
        "message": (
            "Please answer the clarification questions to continue."
            if awaiting else "Resumed successfully."
        ),
    }


@app.get("/search/{run_id}/status")
def get_status(run_id: str):
    if run_id not in RUNS:
        raise HTTPException(status_code=404, detail="Run not found")
    return RUNS[run_id]


@app.get("/search/{run_id}/report")
def get_report(run_id: str):
    if run_id not in RUNS:
        raise HTTPException(status_code=404, detail="Run not found")
    run = RUNS[run_id]
    brief = run.get("brief")
    if not brief:
        raise HTTPException(status_code=404, detail="Report not ready yet")
    return {
        "run_id": run_id,
        "brief": brief,
        "markdown": run.get("markdown"),
    }
