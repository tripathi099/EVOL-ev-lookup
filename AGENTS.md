# Repository Guidelines

## Project Structure & Module Organization

- `app.py`: Flask web app (routes, API endpoints, dataset/model loading).
- `model.py`: Training script that builds the scikit-learn model artifacts.
- `package-lock.json`: Present, but no Node build is currently defined (no `package.json`).
- `templates/`: Jinja2 HTML templates (e.g., `index.html`, `predict.html`).
- `static/`: Frontend assets and data:
  - `static/css/`, `static/js/`, `static/images/`
  - `static/data/electric_vehicle_dataset.csv` (source dataset)
  - `static/model/*.pkl` (trained model, scaler, encoders)

## Build, Test, and Development Commands

This repo is primarily a Python/Flask app (no build step).

- Create/activate venv: `python -m venv .venv && source .venv/bin/activate`
- Install deps (typical): `pip install flask flask-cors pandas joblib scikit-learn google-generativeai`
- Run locally: `python app.py` (starts Flask in debug mode)
- Retrain model artifacts: `python model.py` (writes to `static/model/`)

## Coding Style & Naming Conventions

- Python: 4-space indentation, PEP 8 naming (`snake_case` for functions/vars, `CapWords` for classes).
- Keep Flask routes small; move heavy logic into helper functions/modules if it grows.
- Frontend: prefer `kebab-case` for CSS classes and file names (existing `static/css/*.css` patterns).
- Formatting/linting: no repo-standard tool is configured yet—keep changes minimal and consistently formatted.

## Testing Guidelines

- No automated test suite is currently included.
- If adding tests, prefer `pytest` under `tests/` with names like `test_<feature>.py`.
- Quick sanity checks: start the app and hit key pages (`/`, `/predict`, `/interactive_map`) after changes.

## Commit & Pull Request Guidelines

- Git metadata is not present in this workspace; use Conventional Commits by default:
  - Example: `feat: add county/city validation` or `fix: handle empty search queries`
- PRs should include: what changed, how to run/verify, and screenshots for template/CSS/JS changes.

## Security & Configuration Tips

- Do not hardcode API keys. Use environment variables (e.g., `GEMINI_API_KEY`) and document them.
- Avoid committing local-only artifacts like `.venv/` and IDE settings (`.idea/`) in version control.
