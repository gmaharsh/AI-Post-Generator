# BioPost AI — Mrunali's LinkedIn Draft Agent

An AI micro-agent platform that discovers the latest bioinformatics/genomics papers, writes authentic LinkedIn post drafts in Mrunali's voice, and delivers them daily via Email + SMS for a 1-click post workflow.

## Architecture

```
Trigger (Cron 6AM EST)
   ↓
LangGraph Workflow
├── [PARALLEL] TrendScout (SerpAPI) + PaperScout (PubMed / bioRxiv + User Queue)
├── FastFilter (Groq) — drops irrelevant/already-seen papers
├── InsightExtractor (Anthropic Sonnet) — Few-Shot + Resume Context + User Feedback
│   └── Evaluator-Optimizer Loop (score < 8 → rewrite, score ≥ 8 → proceed)
└── NotificationEngine — Email (HTML) + Twilio SMS + DB Save
       ↓
Next.js Dashboard — 30-day history, star ratings, queue topics
```

## Setup

### 1. Backend

```bash
cd backend
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
# Fill in your API keys in .env
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev  # http://localhost:3000
```

### 3. Run the backend API

```bash
cd backend
source .venv/bin/activate
uvicorn main:app --reload --port 8000
```

### 4. Trigger the agent manually

```bash
cd backend
source .venv/bin/activate
python run.py --topic "Spatial Transcriptomics OR scRNA-seq"
```

## Automation (6AM EST Daily)

### Local Cron
```bash
# Run: crontab -e, then add:
0 11 * * * cd /path/to/Mrunali/backend && /path/to/.venv/bin/python run.py >> /tmp/post_agent.log 2>&1
```

### GitHub Actions
Push to GitHub → Actions automatically runs daily at 6AM EST.
Add all API keys as GitHub Secrets (see `.github/workflows/daily_run.yml`).

## Environment Variables (`.env`)

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Claude Sonnet (generation + evaluation) |
| `GROQ_API_KEY` | Llama3 (fast filter) |
| `SERPAPI_API_KEY` | LinkedIn/Google trend search |
| `TWILIO_*` | SMS notifications |
| `EMAIL_*` | Gmail SMTP delivery |
| `LANGCHAIN_API_KEY` | LangSmith monitoring |
| `DATABASE_URL` | SQLite (default) or Postgres URL |
