# Architecture — Joveo Talent Market Scout Agent

## Graph overview

The agent is an explicit LangGraph `StateGraph`, not a single LLM prompt. The graph owns all routing decisions.

### State (`TalentScoutState`)

A typed `TypedDict` carried through every node:

| Field | Purpose |
|---|---|
| `role` | Job role from the hiring request |
| `location` | Job location |
| `experience` | Experience level (optional) |
| `work_mode` | Remote / hybrid / on-site (optional) |
| `currency` | Target salary currency |
| `target_count` | Target number of postings |
| `clarification_questions` | Questions to ask the user (when ambiguous) |
| `user_answers` | Answers supplied after resume |
| `search_plan` | Title variants, location, date range, target count |
| `postings` | Raw postings fetched from the jobs API |
| `unique_postings` | Deduplicated postings |
| `retry_count` | Number of search broadenings (max 2) |
| `search_status` | `planning`, `fetching`, `enough`, `insufficient`, `done`, `error` |
| `market_analysis` | Demand, compensation, skills results |
| `final_report` | Validated Pydantic report |
| `errors` | Non-fatal error messages |
| `thread_id` | Checkpointer thread for resume |
| `awaiting_user_input` | Whether the graph is paused at an interrupt |

## Nodes

1. **Intake** — accept role, location and optional hiring details; validate required fields.
2. **Clarification** — identify ambiguity (vague role/location), generate 1–3 targeted questions, `interrupt()` to pause.
3. **Search Planner** — draft title variants, location filter, date range and target count.
4. **Human Approval** (recommended) — recruiter approves or edits the search plan before fetching.
5. **Job Fetcher** — call the Adzuna jobs API through a LangChain `@tool`.
6. **Deduplication** — remove repeated listings (external job ID / canonical URL, then company+title+location fallback).
7. **Result Evaluator** — decide whether enough relevant postings were collected.
8. **Search Broadener** — expand the search (max 2 retries), then continue with what we have.
9. **Market Analyzer** — compute demand, compensation and skills; batch >200 postings.
10. **Report Generator** — produce validated JSON + Markdown brief with confidence tags and run notes.

## Edges & routing decisions

- **Request clear?** → if no, route to Clarification (interrupt); if yes, route to Search Planner.
- **Enough relevant postings?** → if yes or retries used up, route to Market Analyzer; if no and retries remain, route to Search Broadener → Job Fetcher.

## Human-in-the-loop

The graph uses `langgraph.types.interrupt()` to pause at the Clarification node (and optionally at Human Approval). Resuming uses `Command(resume=answers)` with the same `thread_id` and a `MemorySaver`/`PostgresSaver` checkpointer, so a paused run continues exactly where it stopped.

## Deterministic analysis

- Salary: normalized to one currency/pay period; median and Q1/Q3 computed with NumPy (never by the LLM); missing/invalid salaries excluded; disclosure share reported.
- Skills: normalization dictionary merges variants (Postgres/PostgreSQL, React.js/ReactJS, AWS/Amazon Web Services); each skill counted at most once per posting.
- Duplicates: external job ID or canonical URL preferred; company+title+location as fallback; similarity only as last resort.

## Confidence & hiring outlook

- Confidence per insight: High / Medium / Low, based on evidence volume and consistency (explicit thresholds).
- Hiring outlook: rule-based (posting volume, unique employers, skill combinations, salary competitiveness); labelled as a market estimate, not a proven prediction. One of Favourable / Competitive / Hard to fill.

## Tech stack

Backend: Python, FastAPI, LangGraph, LangChain, Pydantic, Pandas, NumPy, Adzuna API, Gemini/OpenAI.
Frontend: React, TypeScript, Tailwind CSS, Recharts.
Dev checkpointing: LangGraph MemorySaver; production: PostgreSQL-backed checkpointer.
Deployment: Vercel (frontend) + Render (backend) + managed PostgreSQL.

## Failure modes (honest self-assessment)

- Jobs API rate limits / timeouts: retried with backoff; graceful degradation with limited-evidence report.
- Missing salary data: reported as unavailable with accurate disclosure share.
- Niche roles / tiny locations: search broadened up to twice; if still few postings, report is honest about thin evidence.
- Vague / unanswered clarification: graph proceeds with best-effort assumptions, flagged in run notes.
- Malformed LLM output: caught by Pydantic validation; retry or fallback handling.
