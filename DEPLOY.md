# Deployment — Talent Market Scout Agent

Recommended stack (from the blueprint): **Render** for the FastAPI backend, **Vercel** for the React frontend.

## Prerequisites

- A public GitHub repository (required by the assessment)
- A free [Adzuna API key](https://www.adzuna.com/usage/api/) (`ADZUNA_APP_ID`, `ADZUNA_APP_KEY`)
- An LLM API key — Gemini (`GEMINI_API_KEY`) or OpenAI (`OPENAI_API_KEY`)
- Accounts at [render.com](https://render.com) and [vercel.com](https://vercel.com)

## 1. Push to GitHub

```bash
cd talent-market-scout-agent
git init
git add .
git commit -m "Initial commit: Talent Market Scout Agent"
git remote add origin https://github.com/<your-username>/talent-market-scout-agent.git
git branch -M main
git push -u origin main
```

Make sure **no `.env` file with real keys is committed** — only `.env.example`.

## 2. Deploy the backend (Render)

1. In Render, create a **New → Web Service** and connect your GitHub repo.
2. Configure:
   - **Runtime**: Python 3
   - **Build command**: `pip install -r backend/requirements.txt`
   - **Start command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Working directory**: `backend` (Render lets you set the repo subdirectory, or use `cd backend && uvicorn ...`)
3. Add **Environment Variables** in Render:
   ```
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=<your-gemini-key>
   # or OPENAI_API_KEY=<your-openai-key> if using OpenAI
   ADZUNA_APP_ID=<your-adzuna-app-id>
   ADZUNA_APP_KEY=<your-adzuna-app-key>
   ADZUNA_COUNTRY=in
   DEFAULT_TARGET_COUNT=50
   MAX_BROADENING_RETRIES=2
   ```
4. Note the backend URL, e.g. `https://talent-scout-backend.onrender.com`.

### ⚠️ Important: Checkpointer limitation

The current dev backend uses LangGraph `MemorySaver` (in-memory). On Render, the service may spin down or restart, which **clears paused runs**. If a recruiter is midway through answering clarification questions and the service restarts, that paused run is lost.

For a production deployment you should swap `MemorySaver` for a **PostgreSQL-backed checkpointer** (`PostgresSaver` from `langgraph-postgres`) and point it at a managed PostgreSQL database. The blueprint lists this as the production checkpointing option.

## 3. Deploy the frontend (Vercel)

1. In Vercel, **Add New → Project** and import the same GitHub repo.
2. Configure:
   - **Framework preset**: Vite
   - **Root directory**: `frontend` (or the repo root if you only have one project)
   - **Build command**: `npm run build`
   - **Output directory**: `dist`
   - **Install command**: `npm install`
3. Add **Environment Variable**:
   ```
   VITE_API_BASE=https://talent-scout-backend.onrender.com/api
   ```
   (Use your actual Render backend URL.)
4. Deploy. Vercel gives you a frontend URL, e.g. `https://talent-scout-agent.vercel.app`.

## 4. Wire CORS (already open, tighten for production)

`backend/app/main.py` currently allows all origins (`allow_origins=["*"]`). For production, restrict it to your Vercel domain:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://talent-scout-agent.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

Then redeploy the backend.

## 5. Verify the live deployment

1. Open your Vercel URL.
2. Start a **clear** search (e.g. "Data Analyst, Bangalore") — should go straight to a report.
3. Start an **ambiguous** search (e.g. "Engineer, Texas") — should pause with 3 questions, let you answer, then resume and produce a report.
4. Confirm both JSON and Markdown briefs load.

## Optional: Production database (PostgreSQL)

If you want to persist searches, postings, and reports across restarts (and enable the PostgreSQL checkpointer):

1. Create a managed PostgreSQL database on Render (or use any Postgres provider).
2. Add `DATABASE_URL` to Render env vars.
3. Replace `MemorySaver()` in `backend/app/graph.py` with `PostgresSaver` (from `langgraph-postgres`) and run any required migrations/setup.

## Quick checklist

- [ ] GitHub repo is public
- [ ] `.env` is **not** committed (only `.env.example`)
- [ ] Backend deployed on Render with all env vars
- [ ] Frontend deployed on Vercel with `VITE_API_BASE`
- [ ] CORS allows the Vercel domain
- [ ] Clear + ambiguous test runs both work
- [ ] Demo video (2–3 min) recorded and linked in submission
