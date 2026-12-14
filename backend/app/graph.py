"""LangGraph StateGraph for the Talent Market Scout Agent.

The graph owns all routing decisions:
  1. Request clear?       -> clarify (interrupt) or skip to search planning
  2. Enough postings?     -> analyse or broaden (max 2 retries) then analyse

Human-in-the-loop uses langgraph.types.interrupt() to pause and
Command(resume=...) to resume on the same thread_id with a checkpointer.
"""

from typing import Any, Dict, List, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command, interrupt
from langchain_core.runnables import RunnableConfig

from app.state import TalentScoutState
from app.tools import search_jobs, JOBS_TOOLS
from app.analysis import run_market_analysis
from app.report import generate_brief, brief_to_markdown
from app.config import settings


# ---------------------------------------------------------------------------
# Helper: LLM call for clarification questions and search planning
# ---------------------------------------------------------------------------
def _call_llm(messages: List[dict]) -> str:
    """Call the configured LLM provider (Gemini or OpenAI). Falls back to a
    deterministic response when no API key is configured so the flow is
    demonstrable end to end."""
    provider = settings.llm_provider.lower()

    if provider == "gemini" and settings.gemini_api_key:
        try:
            import google.generativeai as genai  # type: ignore
            genai.configure(api_key=settings.gemini_api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            text = "\n".join(m.get("content", "") for m in messages)
            resp = model.generate_content(text)
            return resp.text or ""
        except Exception:
            pass

    if provider == "openai" and settings.openai_api_key:
        try:
            from openai import OpenAI  # type: ignore
            client = OpenAI(api_key=settings.openai_api_key)
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.3,
            )
            return resp.choices[0].message.content or ""
        except Exception:
            pass

    # Deterministic fallback (no API key configured)
    joined = " ".join(m.get("content", "") for m in messages)
    if "question" in joined.lower() or "clarif" in joined.lower():
        return (
            "1. What is the exact job title?\n"
            "2. Could you specify the city or area within that location?\n"
            "3. What experience level are you targeting?"
        )
    return "Search plan: search for the role in the location over the last 30 days."


def _extract_questions(text: str) -> List[str]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    questions: List[str] = []
    for l in lines:
        cleaned = l.lstrip("1234567890.-) ").strip()
        if cleaned and len(questions) < 3:
            questions.append(cleaned)
    if not questions:
        questions = [
            "Could you clarify the specific role you want to hire for?",
            "Could you specify the city or area within that location?",
            "What experience level are you targeting?",
        ]
    return questions[:3]


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------
def intake_node(state: TalentScoutState) -> TalentScoutState:
    """Accept the hiring request and store it in typed state."""
    return {
        **state,
        "search_status": "planning",
        "errors": [],
        "retry_count": 0,
        "postings": [],
        "unique_postings": [],
    }


def clarification_node(state: TalentScoutState) -> Command:
    """Decide if clarification is needed; if so, interrupt and ask 1-3 questions."""
    role = (state.get("role") or "").strip()
    location = (state.get("location") or "").strip()

    # Heuristic: role and location must be specific enough (not a single vague word)
    vague = {"engineer", "developer", "manager", "analyst", "specialist", "staff", ""}
    needs_clarification = False
    if not role or not location:
        needs_clarification = True
    elif role.lower() in vague or location.lower() in vague:
        needs_clarification = True

    if not needs_clarification:
        # Already clear: skip the pause, proceed to search planning
        return Command(goto="search_planner", update={
            "clarification_questions": [],
            "user_answers": {},
            "awaiting_user_input": False,
        })

    messages = [
        {"role": "system", "content": "You are a recruiter's assistant. The hiring request is ambiguous. "
         "Ask exactly 3 short questions, one per line, in this order: exact job title, city, experience level."},
        {"role": "user", "content": f"Role: {role}\nLocation: {location}\n"
         f"Experience: {state.get('experience') or 'not specified'}\n"
         f"Work mode: {state.get('work_mode') or 'not specified'}"},
    ]
    text = _call_llm(messages)
    questions = _extract_questions(text)

    # Pause for the user (human-in-the-loop). Resume with Command(resume=answers).
    user_input = interrupt({
        "questions": questions,
        "role": role,
        "location": location,
        "message": "The hiring request is ambiguous. Please answer the clarification questions to continue.",
    })

    # user_input is the resume payload (answers)
    answers = {}
    if isinstance(user_input, dict):
        answers = user_input
    elif isinstance(user_input, str):
        answers = {"answers": user_input}

    return Command(goto="search_planner", update={
        "clarification_questions": questions,
        "user_answers": answers,
        "awaiting_user_input": False,
        "role": answers.get("q0") or role,
        "location": answers.get("q1") or location,
        "experience": answers.get("q2") or state.get("experience", ""),
    })


def search_planner_node(state: TalentScoutState) -> TalentScoutState:
    """Draft a search plan: title variants, location, date range, target count."""
    role = state.get("role", "")
    location = state.get("location", "")
    experience = state.get("experience") or ""
    work_mode = state.get("work_mode") or ""
    target_count = state.get("target_count") or settings.default_target_count

    variants = [role]
    low = role.lower()
    if "python" in low:
        variants += ["Python Developer", "Python Engineer", "Backend Python"]
    if "engineer" in low:
        variants += ["Software Engineer", "Backend Engineer"]
    if "data" in low:
        variants += ["Data Engineer", "Data Analyst"]

    messages = [
        {"role": "system", "content": "Draft a concise search plan as JSON with keys: title_variants, "
         "location, date_range, target_count, work_mode, experience."},
        {"role": "user", "content": f"Role: {role}\nLocation: {location}\n"
         f"Experience: {experience}\nWork mode: {work_mode}\nTarget count: {target_count}"},
    ]
    text = _call_llm(messages)

    plan: Dict[str, Any] = {
        "title_variants": list(dict.fromkeys(variants))[:5],
        "location": location,
        "date_range": "last 30 days",
        "target_count": int(target_count),
        "work_mode": work_mode or None,
        "experience": experience or None,
    }

    return Command(goto="human_approval", update={"search_plan": plan})


def human_approval_node(state: TalentScoutState) -> Command:
    """Recommended pause: recruiter approves or edits the search plan before fetching.

    In the basic flow this auto-approves; the UI can submit edits via resume.
    """
    plan = state.get("search_plan") or {}
    resume = state.get("user_answers") or {}
    # If the recruiter submitted edits through the resume payload, apply them.
    if resume and isinstance(resume, dict) and "search_plan" in resume:
        plan = resume["search_plan"]

    return Command(goto="job_fetcher", update={"search_plan": plan})


def job_fetcher_node(state: TalentScoutState) -> TalentScoutState:
    """Call the Adzuna jobs API through a LangChain tool and collect postings."""
    plan = state.get("search_plan") or {}
    variants: List[str] = plan.get("title_variants") or [state.get("role", "")]
    location: str = plan.get("location") or state.get("location", "")
    target_count: int = int(plan.get("target_count") or state.get("target_count") or 50)

    all_postings: List[Dict[str, Any]] = []
    per_variant = max(1, target_count // max(len(variants), 1))

    for variant in variants:
        try:
            result = search_jobs.invoke({
                "role": variant,
                "location": location,
                "results_per_page": per_variant,
                "page": 1,
                "experience": plan.get("experience"),
                "work_mode": plan.get("work_mode"),
            })
            if isinstance(result, list):
                all_postings.extend(result)
        except Exception as exc:
            state.setdefault("errors", []).append(
                f"Job fetch failed for '{variant}': {exc}"
            )

    existing = state.get("postings") or []
    combined = existing + all_postings

    return {
        **state,
        "postings": combined,
        "search_status": "fetching",
    }


def deduplication_node(state: TalentScoutState) -> TalentScoutState:
    """Remove repeated listings while preserving distinct vacancies.

    Prefer external job ID / canonical URL; fall back to company+title+location.
    """
    postings: List[Dict[str, Any]] = state.get("postings") or []
    seen: set = set()
    unique: List[Dict[str, Any]] = []

    for p in postings:
        pid = p.get("id") or ""
        url = p.get("url") or ""
        key = pid or url
        if not key:
            key = f"{(p.get('company') or '').lower()}|{(p.get('title') or '').lower()}|{(p.get('location') or '').lower()}"
        if key in seen:
            continue
        seen.add(key)
        unique.append(p)

    return {
        **state,
        "unique_postings": unique,
    }


def result_evaluator_node(state: TalentScoutState) -> Command:
    """Decide whether enough relevant postings were collected."""
    unique = state.get("unique_postings") or []
    target = int(state.get("target_count") or settings.default_target_count)
    retry_count = int(state.get("retry_count") or 0)
    max_retries = int(settings.max_broadening_retries)

    enough = len(unique) >= max(10, target // 2) or len(unique) >= 10

    if enough or retry_count >= max_retries:
        goto = "market_analyzer"
        status = "enough" if enough else "insufficient"
        return Command(goto=goto, update={"search_status": status})

    # Not enough and retries remain: broaden the search
    return Command(goto="search_broadener", update={"search_status": "insufficient"})


def search_broadener_node(state: TalentScoutState) -> Command:
    """Broaden the search (max 2 retries): drop experience/work_mode filters,
    widen location, add more title variants."""
    retry_count = int(state.get("retry_count") or 0) + 1
    plan = dict(state.get("search_plan") or {})

    if retry_count == 1:
        plan["title_variants"] = list(dict.fromkeys(
            plan.get("title_variants", []) + ["developer", "engineer", "programmer"]
        ))[:8]
        plan["experience"] = None
    else:
        plan["date_range"] = "last 90 days"
        plan["work_mode"] = None

    return Command(goto="job_fetcher", update={
        "search_plan": plan,
        "retry_count": retry_count,
    })


def market_analyzer_node(state: TalentScoutState) -> TalentScoutState:
    """Analyse demand, compensation and skills deterministically (NumPy)."""
    postings: List[Dict[str, Any]] = state.get("unique_postings") or []
    currency: str = state.get("currency") or "INR"

    analysis = run_market_analysis(postings, currency=currency)
    return {
        **state,
        "market_analysis": analysis,
        "search_status": "done",
    }


def report_generator_node(state: TalentScoutState) -> TalentScoutState:
    """Produce validated JSON + Markdown brief via Pydantic models."""
    role = state.get("role", "")
    location = state.get("location", "")
    analysis = state.get("market_analysis") or {}
    currency = state.get("currency") or "INR"

    run_notes: Dict[str, Any] = {
        "questions_asked": state.get("clarification_questions") or [],
        "answers_given": state.get("user_answers") or {},
        "postings_analysed": len(state.get("unique_postings") or []),
        "raw_postings_fetched": len(state.get("postings") or []),
        "search_broadening_retries": int(state.get("retry_count") or 0),
        "assumptions": [
            "Salaries normalized to annual in the selected currency.",
            "Skills counted once per posting; spelling variants merged.",
            "Hiring outlook is a rule-based market estimate, not a proven prediction.",
        ],
        "errors": state.get("errors") or [],
    }
    if state.get("search_status") == "insufficient":
        run_notes["note"] = "Fewer postings than desired; search broadened up to " \
                            f"{settings.max_broadening_retries} time(s). Report based on available data."

    brief = generate_brief(role, location, analysis, run_notes, currency=currency)
    markdown = brief_to_markdown(brief)

    return {
        **state,
        "final_report": brief.model_dump(),
        "final_report_markdown": markdown,
        "search_status": "done",
    }


# ---------------------------------------------------------------------------
# Graph assembly
# ---------------------------------------------------------------------------
def build_graph(checkpointer=None):
    """Build and compile the LangGraph StateGraph."""
    if checkpointer is None:
        checkpointer = MemorySaver()

    builder = StateGraph(TalentScoutState)

    builder.add_node("intake", intake_node)
    builder.add_node("clarification", clarification_node)
    builder.add_node("search_planner", search_planner_node)
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("job_fetcher", job_fetcher_node)
    builder.add_node("deduplication", deduplication_node)
    builder.add_node("result_evaluator", result_evaluator_node)
    builder.add_node("search_broadener", search_broadener_node)
    builder.add_node("market_analyzer", market_analyzer_node)
    builder.add_node("report_generator", report_generator_node)

    builder.set_entry_point("intake")

    # Intake -> Clarification (clarification decides whether to pause or skip)
    builder.add_edge("intake", "clarification")

    # Search planner -> Human approval -> Job fetcher
    builder.add_edge("search_planner", "human_approval")
    builder.add_edge("human_approval", "job_fetcher")

    # Job fetcher -> Deduplication -> Result evaluator
    builder.add_edge("job_fetcher", "deduplication")
    builder.add_edge("deduplication", "result_evaluator")

    # Result evaluator routes: market_analyzer OR search_broadener (handled via Command inside node)
    # Search broadener -> job fetcher (handled via Command inside node)

    # Terminal
    builder.add_edge("market_analyzer", "report_generator")
    builder.add_edge("report_generator", END)

    return builder.compile(checkpointer=checkpointer)


# Compiled graph with in-memory checkpointer (dev). Production: PostgresSaver.
graph = build_graph()

__all__ = ["graph", "build_graph", "TalentScoutState"]
