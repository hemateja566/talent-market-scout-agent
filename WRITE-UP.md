# WRITE-UP — Talent Market Scout Agent

## Architecture

The agent is an explicit LangGraph `StateGraph` with a typed `TalentScoutState` carried through ten nodes:
Intake → Clarification → Search Planner → (Human Approval) → Job Fetcher → Deduplication → Result Evaluator → Search Broadener → Market Analyzer → Report Generator.

Two conditional edges own the routing decisions: (1) "Request clear?" — skip clarification when the role and location are specific, otherwise pause and ask 1–3 targeted questions; (2) "Enough relevant postings?" — broaden the search at most twice, then continue with what we have and say so in the brief.

The jobs API (Adzuna) is exposed as a LangChain `@tool` bound to the model. The final brief is produced through Pydantic models (not free-text parsing) and emitted as both JSON and readable Markdown. Dev checkpointing uses LangGraph `MemorySaver`; production would use a PostgreSQL-backed checkpointer.

## Human-in-the-loop

When the intake request is ambiguous (for example "Engineer, Texas"), the Clarification node calls `interrupt()` with 1–3 targeted questions and the graph pauses. The recruiter answers through the UI, and the run resumes with `Command(resume=answers)` on the same `thread_id`, so state (questions, answers, search plan) is preserved exactly. If the request is already clear, the pause is skipped entirely.

## Analysis approach

Salary is normalized to one currency and pay period, then median/Q1/Q3 are computed with NumPy — never delegated to the LLM. Missing or invalid salaries are excluded and the disclosure share is reported. Skills are normalized with a dictionary (Postgres/PostgreSQL, React.js/ReactJS, AWS/Amazon Web Services) and counted once per posting. Duplicates are detected by external job ID/canonical URL, with company+title+location as fallback.

Each insight carries a confidence tag (High/Medium/Low) defined by explicit thresholds on evidence volume and consistency. The hiring outlook (Favourable/Competitive/Hard to fill) is a transparent rule-based estimate based on posting volume, unique employers and salary competitiveness — labelled as a market estimate, not a proven prediction.

## Failure modes

- Jobs API rate limits/timeouts: retried with backoff; graceful degradation to a limited-evidence report.
- Missing salary data: reported as unavailable with an accurate disclosure share.
- Niche roles/small locations: search broadened up to twice; thin evidence is flagged in run notes.
- Vague/unanswered clarification: best-effort assumptions proceed, flagged in run notes.
- Malformed LLM output: caught by Pydantic validation; retry or fallback applied.

## What's next

- Deployed public demo link (Vercel + Render).
- Second pause: recruiter approves/edits the search plan before fetching.
- Parallel batch analysis with LangGraph `Send` API for >200 postings.
- Long-term memory with LangGraph `Store` (remember currency preference across runs).
- Multi-city talent comparison and historical market trends.
- PDF export and team workspace.

## Constraints honoured

- No off-the-shelf labour-market/salary product as the core; agent logic built from scratch.
- No API keys or secrets committed (`.env.example` only).
- Assessment document not committed to the repo.
- Every component can be explained; AI coding tools used only as assistance.
