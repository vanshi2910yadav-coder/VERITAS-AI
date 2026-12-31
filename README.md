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
| Video screening | OpenCV forensics, plus an experimental Sightengine AI estimate on 3 sampled frames |

## Fraud Check

Runs in the browser using simple rules: scam message warning signs, lookalike website names and payment QR details. It shows the cyber crime helpline 1930. A clean result does not mean something is safe.

## Accounts and interface

- Welcome page with sign up and log in
- Private scan history for each user
- My Account: name, optional phone, email and a library of scan names and results (uploaded files are not stored there)
- Scan dashboard, light and dark themes

Passwords are stored as salted PBKDF2 hashes, and repeated failed logins are temporarily blocked.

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

See the `.env.example` files for settings. Set `VERITAS_SECRET_KEY` to a long random value to turn login on; without it the app is open and history is shared. AI image and deepfake estimates need `SIGHTENGINE_API_USER` and `SIGHTENGINE_API_SECRET`. `VERITAS_AI_DAILY_LIMIT` caps image scans per day (default 6).

## Tests

```powershell
cd backend
python -m pytest tests -q
```

## Limitations

- Results are screening estimates, not proof that something is safe, fake or authentic.
- There is no password reset or email verification.
- History shows your scans among the latest 50 across all users.
- Video checks do not analyse motion or audio.
- When AI detection is on, images are sent to Sightengine, a third party.
- The daily AI limit resets when the server restarts.

## Roadmap

- Password reset and email verification
- Rate limiting for scan requests
- Full video and audio analysis

## SMS spam model

TF-IDF and Logistic Regression, trained with `ml/train_sms.py`. On 1,035 unseen messages: accuracy 98.1%, spam precision 93.7%, recall 90.8%. It is a second opinion next to the rules and misses many newer Indian scams.

Data: SMS Spam Collection by T. Almeida and J. Hidalgo, UCI Machine Learning Repository, https://doi.org/10.24432/C5CC84, licensed under CC BY 4.0.
