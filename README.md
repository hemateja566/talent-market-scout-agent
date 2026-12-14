# Joveo Talent Market Scout Agent

A human-in-the-loop AI agent, built with LangGraph and LangChain, that turns a hiring request into an evidence-backed talent market brief:
how many jobs are open, what they pay, which skills employers want, and how hard the role will be to hire.

## Project structure

```
talent-market-scout-agent/
├── backend/                 # Python + FastAPI + LangGraph agent
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI app & API endpoints
│   │   ├── config.py        # Environment configuration
│   │   ├── state.py         # Typed LangGraph state
│   │   ├── schemas.py       # Pydantic request/report models
│   │   ├── tools.py         # Adzuna jobs API LangChain tool
│   │   ├── analysis.py      # Salary, skill & demand analysis
│   │   ├── report.py        # JSON + Markdown brief generation
│   │   └── graph.py         # LangGraph StateGraph (nodes, edges, routing)
│   ├── requirements.txt
│   └── .env.example
├── frontend/                # React + TypeScript + Tailwind dashboard
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── types.ts
│       ├── services/api.ts
│       ├── components/
│       │   ├── Dashboard.tsx
│       │   ├── NewMarketSearch.tsx
│       │   ├── AgentConversation.tsx
│       │   ├── MarketIntelligenceReport.tsx
│       │   └── JobEvidence.tsx
│       └── pages/
├── samples/                 # Two sample runs (clear + ambiguous)
│   ├── clear_request/
│   │   ├── brief.json
│   │   ├── brief.md
│   │   └── conversation.json
│   └── ambiguous_request/
│       ├── brief.json
│       ├── brief.md
│       └── conversation.json
├── WRITE-UP.md              # 1-page write-up: architecture, HITL, failure modes, what's next
├── ARCHITECTURE.md          # Detailed architecture notes
├── README.md                # Setup, how to run, limitations
├── .gitignore
└── LICENSE
```

## Core agent workflow (LangGraph)

```
Recruiter input
    |
    v
Intake node
    |
    v
Request clear? ----No----> Interrupt (ask 1-3 questions) --Resume--> Search planner
   |                          |                                      |
  Yes                        |                                 Human approval (optional)
   |                          |                                      |
   +----------Search planner--+                                      |
               |                                                     |
               v                                                     |
        Job fetcher (Adzuna API tool)                                |
               |                                                     |
               v                                                     |
        Deduplication                                                |
               |                                                     |
               v                                                     |
   Enough relevant postings?                                        |
      /        \                                                    |
     No         Yes / retries used                                 |
     |           |                                                 |
     v           |                                                 |
Search broadener+---------------------------------------------------+
(max 2 retries)                                                     |
     |                                                              |
     +------------ Fetch again -------------------------------------+
               |
               v
        Market analysis
               |
               v
        Pydantic report output
               |
               v
        JSON + Markdown + UI
```


## tech stack

| Layer | Technology |
|---|---|
| Frontend | React + TypeScript, Tailwind CSS, Recharts |
| Backend | Python + FastAPI |
| Agent orchestration | LangGraph (StateGraph, interrupts, checkpointer) |
| LLM integration | LangChain |
| LLM provider | Gemini or OpenAI |
| Jobs data | Adzuna API |
| Validation | Pydantic |
| Data processing | Pandas + NumPy |
| Database | PostgreSQL (MemorySaver for dev) |
| Deployment | Vercel + Render; managed PostgreSQL |

## Quick start

### Backend

```bash
cd backend
cp .env.example .env
# fill in your ADZUNA_APP_ID, ADZUNA_APP_KEY and LLM API key
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```
