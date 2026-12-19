# VERITAS AI

**Verify Before You Trust.**

VERITAS AI is an AI-powered cybersecurity and digital authenticity detection platform built with a decoupled React + TypeScript + Vite frontend and a modular Python FastAPI backend backed by SQLite, Scikit-learn, and OpenCV.

---

## Project Status: Stage 1 (Foundation)

Stage 1 establishes the core platform architecture:
- Premium dark-navy cybersecurity SaaS landing page with Tailwind CSS and Framer Motion
- Modular FastAPI backend (`routes`, `services`, `database`, `ml`)
- Working `GET /api/health` endpoint reporting real SQLite connectivity, latency, and module readiness
- Real Stage 1 URL & file intake validation (`POST /api/intake/url`, `POST /api/intake/file`) with cryptographic SHA-256 fingerprinting and SQLite WAL persistence
- Deployment-ready configuration for **Vercel** (`frontend/`) and **Render** (`backend/`)

> **Note:** Advanced ML threat scoring and deepfake inference pipelines (`backend/app/ml`) are intentionally deferred until Stage 2 after verifying the Stage 1 foundation.

---

## Repository Structure

```text
VERITAS-AI/
├── frontend/                   # React + TypeScript + Vite + Tailwind CSS + Framer Motion
│   ├── src/
│   │   ├── components/         # Navbar, HeroSection, IntakeConsole, FeaturesSection, etc.
│   │   ├── lib/api.ts          # Typed fetch client for /api/health and /api/intake/*
│   │   └── types/api.ts        # Shared TypeScript API contracts
│   ├── .env.example
│   ├── vercel.json
│   └── vite.config.ts          # Tailwind CSS plugin + /api dev proxy to :8000
├── backend/                    # Python FastAPI backend
│   ├── app/
│   │   ├── main.py             # FastAPI app factory, CORS, lifespan, error handlers
│   │   ├── config.py           # Environment-driven Settings
│   │   ├── schemas.py          # Strict Pydantic request/response validation
│   │   ├── routes/             # health.py, intake.py
│   │   ├── services/           # health_service.py, intake_service.py
│   │   ├── database/           # sqlite.py (WAL init), repository.py
│   │   └── ml/                 # registry.py (Stage 1 ML module readiness)
│   ├── .env.example
│   └── requirements.txt
├── render.yaml                 # Render Python web service blueprint
├── .gitignore
└── README.md
```

---

## Running Locally

### 1. Start the FastAPI Backend

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify health endpoint:
- Open `http://127.0.0.1:8000/api/health` or `http://127.0.0.1:8000/docs`

### 2. Start the Vite Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## Deployment

### Backend on Render
- Use the root [`render.yaml`](render.yaml) blueprint or create a Python Web Service with Root Directory `backend`:
  - **Build Command:** `pip install -r requirements.txt`
  - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - **Health Check Path:** `/api/health`
  - **Environment Variable:** `VERITAS_CORS_ORIGINS=https://your-vercel-app.vercel.app`

### Frontend on Vercel
- Import the repository in Vercel with Root Directory set to `frontend`:
  - **Framework Preset:** Vite
  - **Build Command:** `npm run build`
  - **Output Directory:** `dist`
  - **Environment Variable:** `VITE_API_BASE_URL=https://your-render-service.onrender.com`
