# FitCall Plans Service — Deployment Guide

## Local Setup (Fixed for Windows)

### Prerequisites
- Python 3.11+ → https://www.python.org/downloads/
  - ✅ Check **"Add Python to PATH"** during install
- PostgreSQL → https://www.postgresql.org/download/windows/
- Git Bash (you already have this)

### Run setup
```bash
bash setup.sh
```

The script now auto-detects whether your system uses `python` or `python3`, so it works on Windows Git Bash, macOS, and Linux.

### Start server
```bash
# Windows Git Bash
venv/Scripts/python manage.py runserver

# macOS / Linux
venv/bin/python manage.py runserver
```

---

## Hosting on Vercel

Vercel runs Python via serverless functions. You need:
1. A **Vercel Postgres** database (or any external PostgreSQL URL)
2. Environment variables set in the Vercel dashboard

### Step 1 — Push your code to GitHub

```bash
git init
git add .
git commit -m "feat: RFC-004 workout plans service"
git remote add origin https://github.com/YOUR_USERNAME/fitcall-plans-service.git
git push -u origin main
```

> ⚠️ The `.gitignore` ensures `.env` and `venv/` are never pushed.

### Step 2 — Create a Vercel account & install CLI

```bash
npm install -g vercel
vercel login
```

Or go to https://vercel.com and sign up with GitHub.

### Step 3 — Create a Vercel Postgres database

1. Go to your Vercel dashboard → **Storage** tab
2. Click **Create Database** → choose **Postgres**
3. Name it `fitcall-plans-db`
4. After creation, go to **Settings → Environment Variables**
5. Copy the `DATABASE_URL` value shown there

### Step 4 — Set environment variables on Vercel

In your Vercel project dashboard → **Settings → Environment Variables**, add:

| Variable | Value |
|---|---|
| `SECRET_KEY` | A long random string (generate with: `python -c "import secrets; print(secrets.token_hex(32))"`) |
| `DEBUG` | `False` |
| `DATABASE_URL` | The URL from your Vercel Postgres (Step 3) |
| `JWT_SECRET_KEY` | Must match your Go auth service's JWT secret |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,.vercel.app` |
| `CORS_ALLOWED_ORIGINS` | Your frontend URL, e.g. `https://fitcall.vercel.app` |

### Step 5 — Deploy

```bash
vercel
```

Follow the prompts:
- Link to your GitHub repo
- Set root directory to `.` (current folder)
- Vercel detects Python automatically via `vercel.json`

On every `git push` to `main` after linking, Vercel auto-deploys.

### Step 6 — Run migrations on Vercel

After first deploy, run migrations against your Vercel Postgres:

```bash
# Install dj-database-url locally first
pip install dj-database-url psycopg2-binary

# Set DATABASE_URL in your local .env temporarily, then:
DATABASE_URL="your-vercel-postgres-url" python manage.py migrate
```

Or use the Vercel CLI:
```bash
vercel env pull .env.vercel   # pulls prod env vars locally
source .env.vercel
python manage.py migrate
```

---

## Vercel Limitations to Know

| Thing | Behaviour |
|---|---|
| **Function timeout** | 10s on hobby plan, 60s on Pro |
| **No persistent disk** | Don't use `FileSystemStorage` for uploads — use S3/Cloudinary |
| **Cold starts** | First request after inactivity is slow (~1–2s) |
| **Static files** | Served by WhiteNoise (already configured) |
| **DB connections** | `conn_max_age=600` is set in settings to reuse connections |

---

## Environment Variables Quick Reference

```
# .env (local only — never commit)
SECRET_KEY=...
DEBUG=True
DB_NAME=fitcall_plans
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
JWT_SECRET_KEY=dev-jwt-secret

# Vercel dashboard (production)
SECRET_KEY=<generated>
DEBUG=False
DATABASE_URL=postgresql://...
JWT_SECRET_KEY=<same as Go service>
ALLOWED_HOSTS=localhost,127.0.0.1,.vercel.app
CORS_ALLOWED_ORIGINS=https://yourfrontend.vercel.app
```
