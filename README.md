# EVOL — Electric Vehicle Online Lookup

EVOL is a Flask web app for exploring Washington State electric vehicle (EV) registration data. It serves HTML pages and JSON endpoints for an interactive map, a prompt-based search experience, and an electric-range prediction page backed by a pre-trained scikit-learn model.

## Features

- Dataset overview + charts
- Interactive map (Google Maps) with filters (registrations, longest range, CAFV-eligible, BEV, PHEV)
- Prompt-based search
  - answers some “top X” questions directly from the dataset
  - optionally falls back to Gemini if configured
- Electric range prediction (trained locally via `model.py`)

## Repo layout

```
.
├── app.py
├── model.py
├── requirements.txt
├── templates/
├── static/
│   ├── css/
│   ├── js/
│   ├── images/
│   ├── data/
│   │   └── electric_vehicle_dataset.csv
│   └── model/
│       ├── ev_registration_model.pkl
│       ├── scaler.pkl
│       └── label_encoders.pkl
├── .env.example
└── .gitignore
```

## Requirements

- Python 3.12+ recommended

## Local setup (copy/paste)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Open:
- `http://127.0.0.1:5000`

## Environment variables

Create a `.env` file locally (do not commit it). See `.env.example`.

- `GEMINI_API_KEY` (optional): Enables Gemini fallback for `/search`.
- `GOOGLE_MAPS_API_KEY` (optional): Enables the Interactive Map page.
- `FLASK_DEBUG` (optional): Set `1` for local debug, `0` otherwise.

## Train (or retrain) the model

This regenerates:
- `static/model/ev_registration_model.pkl`
- `static/model/scaler.pkl`
- `static/model/label_encoders.pkl`

```bash
python model.py
```

## Run locally

```bash
python app.py
```

## GitHub push (first time)

```bash
git init
git add .
git commit -m "chore: initial commit"
git branch -M main
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
```

## Deploy to Vercel

### Why there is no `vercel.json`

Vercel’s current Python/Flask guidance supports **zero-config** deployment for Flask apps as long as a module-level Flask `app` object is exported (this repo exports `app` from `app.py`). Using legacy `builds` + `routes` config is no longer necessary for this setup.

### Steps

1) Push the repo to GitHub.
2) In Vercel: **New Project** → import the GitHub repo.
3) In Vercel project settings → **Environment Variables**, add (optional):
   - `GEMINI_API_KEY`
   - `GOOGLE_MAPS_API_KEY`
4) Deploy.

### Testing with `vercel dev` (optional)

If you use the Vercel CLI:

```bash
npm i -g vercel
vercel login
vercel dev
```

Then open the URL printed by `vercel dev`.

## Data/model artifacts: commit or not?

This app needs the dataset and trained model artifacts at runtime:
- `static/data/electric_vehicle_dataset.csv` (~50 MB)
- `static/model/ev_registration_model.pkl` (~61 MB) plus small supporting PKLs

For the simplest deploy on Vercel, keep these files **committed** so the serverless runtime can load them. If you hit size limits on your hosting plan, the minimal alternative is to store them externally (e.g., object storage) and download/cache them during build/startup.

## Known limitations

- **Google Maps JavaScript keys are exposed client-side** by design. Use a restricted key (HTTP referrer restrictions + only required APIs enabled).
- **Cold starts**: Vercel serverless instances may cold start; loading a ~61 MB model + ~50 MB CSV can add noticeable latency on the first request in a new instance.
- **Large artifacts**: The model/dataset increase deployment size; if deploys fail due to size limits, move artifacts to external storage and fetch them at runtime/build time.

