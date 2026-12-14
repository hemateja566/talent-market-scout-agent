"""Typed LangGraph state for the Talent Market Scout Agent.

Every field is documented so the state can be explained field by field,
as required by the assessment.
"""

from typing import TypedDict, List, Dict, Any, Optional


class TalentScoutState(TypedDict, total=False):
    # ---- Hiring request (intake) ----
    role: str                      # Job role, e.g. "Python Developer"
    location: str                  # Job location, e.g. "Hyderabad"
    experience: str                # Experience level, e.g. "2-4 years" (optional)
    work_mode: str                 # remote / hybrid / on-site (optional)
    currency: str                  # Target salary currency, e.g. "INR"
    target_count: int              # Target number of postings to fetch

    # ---- Human-in-the-loop (clarification) ----
    clarification_questions: List[str]   # 1-3 targeted questions when ambiguous
    user_answers: Dict[str, str]         # Answers supplied after resume
    awaiting_user_input: bool            # True while the graph is paused at interrupt

    # ---- Search plan ----
    search_plan: Dict[str, Any]          # title variants, location, date range, target count

    # ---- Job fetching ----
    postings: List[Dict[str, Any]]       # Raw postings fetched from the jobs API
    unique_postings: List[Dict[str, Any]]  # Deduplicated postings
    retry_count: int                     # Number of search broadenings (max 2)
    search_status: str                   # planning | fetching | enough | insufficient | done | error

    # ---- Analysis & report ----
    market_analysis: Dict[str, Any]      # Demand, compensation, skills results
    final_report: Dict[str, Any]         # Validated Pydantic report (serialized)
    final_report_markdown: str           # Rendered Markdown brief
    errors: List[str]                    # Non-fatal error messages

    # ---- Checkpointing ----
    thread_id: str                       # Checkpointer thread id for resume
