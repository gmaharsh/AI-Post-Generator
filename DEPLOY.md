# PostIQ Deployment Guide

PostIQ has two services to deploy:
- **Frontend**: Next.js app → **Vercel** (free, always)
- **Backend**: FastAPI + LangGraph → **Render** (free tier)
- **Database**: SQLite locally, **Supabase** (free Postgres) on cloud

This stack is **100% free forever** — not just a 12-month trial.

---

## Option A: Vercel + Render + Supabase (Recommended — Free Forever)

### 1. Database — Supabase (Free Postgres)

1. Create a free account at [supabase.com](https://supabase.com)
2. Create a new project
3. Go to **Settings → Database → Connection String (URI)**
4. Copy the URI — it looks like: `postgresql://postgres:[password]@db.[ref].supabase.co:5432/postgres`
5. Set this as `DATABASE_URL` in your backend environment variables

### 2. Backend — Render (Free Web Service)

1. Push your code to GitHub
2. Go to [render.com](https://render.com) → New → **Web Service**
3. Connect your GitHub repo
4. Set:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install uv && uv venv && uv pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add all environment variables from `backend/.env.example`
6. **Important**: Set `DATABASE_URL` to your Supabase Postgres URI
7. Deploy!

> **Note**: Render free tier spins down after 15 min inactivity. For a cron job platform, upgrade to the $7/mo plan or use a free "ping" service like UptimeRobot to keep it awake.

### 3. Frontend — Vercel (Free Forever)

1. Go to [vercel.com](https://vercel.com) → New Project
2. Import your GitHub repo
3. Set **Root Directory** to `frontend`
4. Add environment variables:
   ```
   NEXTAUTH_URL=https://your-app.vercel.app
   NEXTAUTH_SECRET=<generate with: openssl rand -base64 32>
   GOOGLE_CLIENT_ID=<from Google Cloud Console>
   GOOGLE_CLIENT_SECRET=<from Google Cloud Console>
   NEXT_PUBLIC_API_URL=https://your-render-backend.onrender.com
   ```
5. In Google Cloud Console, add your Vercel URL to **Authorized Redirect URIs**:
   `https://your-app.vercel.app/api/auth/callback/google`
6. Deploy!

---

## Option B: AWS Free Tier (12 months only)

If you prefer AWS, the free tier (valid for 12 months after signup) supports:

| Service | AWS Equivalent | Free Limit |
|---|---|---|
| Frontend | S3 + CloudFront | 5GB storage, 15GB transfer |
| Backend | EC2 t2.micro | 750 hrs/month |
| Database | RDS db.t3.micro (Postgres) | 750 hrs/month, 20GB storage |
| Cron | AWS EventBridge + Lambda | 1M invocations/month (free forever) |

> **⚠️ Warning**: After 12 months, AWS charges kick in. RDS alone can cost ~$15-25/mo. Use Vercel+Render+Supabase instead for a permanently free setup.

### Quick AWS EC2 setup (if you really want AWS)
```bash
# On EC2 t2.micro (Ubuntu 22.04)
sudo apt update && sudo apt install -y python3-pip nodejs npm git
pip install uv
git clone your-repo && cd Mrunali
cd backend && uv venv && source .venv/bin/activate && uv pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000

# Frontend (build and serve statically)
cd ../frontend && npm install && npm run build
npx serve out -p 3000
```

---

## Cron Job on Cloud (6AM EST Daily)

### On Render (Cron Job service — free)
1. Render → New → **Cron Job**
2. Command: `cd backend && source .venv/bin/activate && python run.py`
3. Schedule: `0 11 * * *` (6AM EST = 11AM UTC)

### On GitHub Actions (already set up)
See `.github/workflows/daily_run.yml` — just add your secrets in GitHub repo settings.

---

## Google OAuth Setup (Required for both options)

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create project → Enable **Google+ API** / **Google Identity API**
3. **Credentials** → Create OAuth 2.0 Client ID
4. Authorized redirect URIs:
   - Local: `http://localhost:3000/api/auth/callback/google`
   - Production: `https://your-app.vercel.app/api/auth/callback/google`
5. Copy `Client ID` and `Client Secret` into your `.env.local` / Vercel env vars
