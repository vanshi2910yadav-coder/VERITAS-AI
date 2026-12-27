# VERITAS AI

**Verify Before You Trust.**

A web app that screens links, emails, files and images for signs of phishing or manipulation.

**Live demo:** https://veritas-ai-five-pi.vercel.app (the backend may take a minute to wake up)

## Features

| Check | How it works |
|---|---|
| Phishing URL detection | Logistic Regression on lexical and character TF-IDF features |
| Email screening (.eml) | Rules for reply-to mismatch, urgent language and risky links |
| File screening | SHA-256 fingerprint, file signature check and static heuristics |
| Image forensics | OpenCV measurements and face presence detection |
| AI-generated image estimate | Sightengine API |
| Face deepfake estimate | Sightengine API |
| Video screening | OpenCV forensics only, with no AI or deepfake verdict |

Also: scan dashboard and history, light and dark themes.

## URL model results

Version `url-phishing-logreg-v1.0.0`: accuracy 92.2%, F1 92.1%, ROC-AUC 97.9% on its test data. Real-world results can differ.

## Architecture

```mermaid
flowchart LR
  U[Browser] --> F[React + TypeScript on Vercel]
  F --> B[FastAPI on Render]
  B --> D[(PostgreSQL / SQLite)]
  B --> M[scikit-learn and OpenCV]
  B --> S[Sightengine API]
```

## Run locally

Backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Frontend, in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

See the `.env.example` files for settings. AI image and deepfake estimates need `SIGHTENGINE_API_USER` and `SIGHTENGINE_API_SECRET`. `VERITAS_AI_DAILY_LIMIT` caps image scans per day (default 6).

## Tests

```powershell
cd backend
python -m pytest tests -q
```

## Limitations

- Results are screening estimates, not proof that something is safe, fake or authentic.
- There is no login yet: **scan history is shared by all visitors.** Do not submit private data.
- When AI detection is on, images are sent to Sightengine, a third party.
- The daily AI limit resets when the server restarts.

## Roadmap

- Login and private scan history
- Rate limiting
- AI-generated video detection
