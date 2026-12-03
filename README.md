# PRIVEX: Contextual Document Privacy Analysis

PRIVEX scans text and documents for sensitive entities, analyzes combinations of quasi-identifiers, estimates uniqueness against an analyst-supplied reference population, and previews targeted transformations. Classroom retrieval and its authorization controls remain in the repository as a legacy demonstration; they are not the product's research focus.

## Current capabilities

| Area | State |
|---|---|
| PII detection | Regex and label heuristics for structured identifiers, names, classroom details, and departments. Optional spaCy path exists; real-world detection quality is not yet evaluated. |
| Context and relationships | Entities are grouped by paragraph (blank lines separate records); graph and identifying-combination rules are prototype heuristics, not semantic relation extraction. |
| Baseline risk | Transparent entity-count score. It is not a calibrated probability. |
| Contextual uniqueness | Optional exact-match comparison against a supplied reference population for detected classroom, seat, and department attributes. Reports matching-record count and `100 / k` indicator. |
| Transformations | Basic/standard/strict anonymization plus a recommendation to transform selected quasi-identifiers toward a requested minimum group size. Recommendation costs use prototype field weights, not measured utility. |
| Document scanning | Text, CSV, PDF, and DOCX uploads are parsed in memory. Document text is not persisted. |
| Accounts | Registration/login and bearer-token protection remain in place. |
| Legacy demo | Classroom retrieval and role-based access controls remain implemented but are paused as a product focus. |

The reference population is supplied per request and is not retained. The uniqueness estimate depends on exact value matching, supported detected attributes, and the representativeness of the supplied population. It is a research indicator, not a probability or a guarantee of anonymity.

The ML classifier training script uses rule-generated labels. Its high accuracy reflects learning those rules and is not evidence of real-world risk prediction; it is excluded from the current product risk decision.

## Quick start (Windows PowerShell)

From the project root, prepare the environment and start the backend:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Set JWT_SECRET in .env to a random value of at least 32 characters.
python -m backend.seed "ChooseADemoPassw0rd"
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

In a second PowerShell terminal from the project root, start the frontend:
```powershell
Set-Location .\frontend
npm install
npm run dev -- --host 127.0.0.1
```

The Vite development server runs at `http://localhost:5173` and proxies `/api` requests to `http://localhost:8000`. The seed command creates fictional demo accounts; use the password supplied to the seed command to sign in.

Run the test suite from the project root with `python -m unittest discover -s tests -t . -v`. The UI supports pasted text and `.txt`, `.csv`, `.pdf`, and `.docx` files.

## Render deployment

The root `render.yaml` defines a single Docker web service that builds and serves both the React frontend and FastAPI backend on the same origin. It also provisions PostgreSQL, generates `JWT_SECRET`, and connects the API to the database. The web service uses Render's free plan; the PostgreSQL plan configured in the Blueprint is paid. Check Render's current pricing before creating the Blueprint.

To publish, push this project to a Git repository you control, then create a new Blueprint in your Render account and select that repository. Render will build the app and provide its public URL after deployment. Do not commit `.env` or paste secrets into the repository; the Blueprint generates the production JWT secret.

## Contextual-risk request

`POST /api/analyze/pii` accepts a bearer token and JSON like:

```json
{
  "text": "Classroom: A-204, Row 3, Column 4\nDepartment: Computer Science",
  "population": [
    {
      "CLASSROOM": "A-204",
      "SEAT_ROW": "3",
      "SEAT_COL": "4",
      "DEPARTMENT": "Computer Science"
    }
  ],
  "target_k": 5
}
```

Use an actual, appropriately authorized reference population for meaningful analysis. The single-row example only illustrates the input shape. The response includes baseline risk, contextual uniqueness, the recommended categories to transform, and a transformed-text preview when a recommendation is available. The uploaded-document endpoint accepts the same population as JSON in the `population_json` form field.

## Research direction

The evaluation plan is in [documentation/research_plan.md](./documentation/research_plan.md). The next research priorities are:

1. Improve entity detection and evaluate it on licensed public PII datasets and synthetic resumes, HR letters, medical forms, and emails.
2. Expand quasi-identifiers and relationship extraction beyond line-level heuristics.
3. Validate population-relative uniqueness on held-out populations.
4. Measure risk reduction and information utility after least-destructive transformations.
5. Compare direct detection, context analysis, relationship analysis, and the full framework on the same corpus.

## Project layout

- `backend/app`: FastAPI APIs, authentication, database schema, audit, and legacy classroom retrieval.
- `ml_engine`: PII detection, relationship analysis, uniqueness helpers, anonymization, and baseline scoring.
- `tests`: unit tests for the privacy-analysis engine and legacy retrieval controls.
- `documentation`: research plan and threat model.
- `frontend`: React/Vite document-analysis interface.
- `docker`: backend container setup and PostgreSQL compose configuration.
# PEIDD-Privacy-Exposure-Intelligence-for-Digital-Document

