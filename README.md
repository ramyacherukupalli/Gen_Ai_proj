# Intelligent ML Notes

Intelligent ML Notes is a web app for generating structured study notes about
machine-learning classification algorithms. Learners can choose their level,
note format, and optional sections, then export generated notes as PDF or
Markdown.

## Features

- Algorithms: Logistic Regression, Decision Tree, Random Forest, SVM, Naive
  Bayes, and K-Nearest Neighbors.
- Difficulty levels: beginner, intermediate, and advanced.
- Formats: detailed, exam-oriented, and quick revision.
- Optional content: formulas, examples, advantages and disadvantages,
  applications, comparisons, and important questions.
- Gemini or Groq text generation, validated before notes are returned.
- PDF and Markdown export.

## Tech stack

- Frontend: React, Vite, Tailwind CSS, Markdown, KaTeX, and Mermaid.
- Backend: Python, FastAPI, Pydantic, Gemini and Groq SDKs, and ReportLab.
- Evaluation: fixed prompt-comparison cases, automatic content metrics, and
  optional human review.

## Project layout

```text
.
├── backend/
│   ├── app/
│   │   ├── prompts/
│   │   │   ├── classification.py      Algorithm-specific prompt content
│   │   │   └── common.py              Shared prompt building blocks
│   │   ├── routes/
│   │   │   ├── general.py             Health, model, and option endpoints
│   │   │   └── notes.py               Generation and export endpoints
│   │   ├── schemas/
│   │   │   ├── request.py             Validated API request models
│   │   │   └── response.py            API response models
│   │   ├── services/
│   │   │   ├── export_service.py      PDF and Markdown export
│   │   │   ├── llm_service.py         Gemini/Groq provider adapter
│   │   │   ├── notes_service.py       Notes generation workflow
│   │   │   ├── prompt_service.py      Prompt selection and construction
│   │   │   └── validation_service.py  Generated-note validation
│   │   ├── config.py                  Environment-based settings
│   │   └── main.py                    FastAPI app and router setup
│   ├── evaluation/
│   │   ├── cases.py                   Fixed evaluation cases
│   │   ├── metrics.py                 Automatic and human-review metrics
│   │   ├── reporting.py               Offline CSV/chart aggregation
│   │   ├── runner.py                  Provider calls and result generation
│   │   ├── pricing.json               Optional model-pricing data
│   │   ├── README.md                  Evaluation run instructions
│   │   ├── REPORT.md                  Recorded evaluation summary
│   │   └── requirements-eval.txt      Optional chart dependency
│   ├── scripts/
│   │   └── run_evaluation.py           Evaluation command-line entry point
│   ├── tests/
│   │   ├── test_evaluation.py
│   │   ├── test_export_service.py
│   │   ├── test_general_routes.py
│   │   ├── test_notes_generation.py
│   │   └── test_validation_service.py
│   ├── .env.example                   Backend configuration template
│   └── requirements.txt               Backend Python dependencies
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ExportButtons.jsx      Download controls
│   │   │   ├── NotesDisplay.jsx       Render generated notes
│   │   │   └── TopicForm.jsx           Algorithm and format form
│   │   ├── services/
│   │   │   └── api.js                 Backend API client
│   │   ├── App.jsx                     Main application UI
│   │   ├── index.css                  Global styles
│   │   └── main.jsx                   React entry point
│   ├── index.html                     Vite HTML entry point
│   ├── package.json                   Frontend scripts and dependencies
│   ├── package-lock.json              Locked npm dependency versions
│   ├── postcss.config.js              PostCSS configuration
│   ├── tailwind.config.js             Tailwind configuration
│   └── vite.config.js                 Vite configuration
├── .gitignore                         Local secrets, build output, and generated files
└── README.md
```

Local `.env` files, installed dependencies, build output, caches, and generated
evaluation runs are excluded from this overview and are not intended for
version control.

## Requirements

- Python 3.10 or later
- Node.js and npm
- An API key for either Google Gemini or Groq to generate notes

## Setup and run

### Backend

In PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and set **one** provider key:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
# Or use Groq instead:
# GROQ_API_KEY=your-groq-api-key
```

The backend uses Gemini when both provider keys are set. Models can be
overridden with `GEMINI_MODEL` or `GROQ_MODEL`; defaults are defined in
[`backend/.env.example`](backend/.env.example). Start the API from the
`backend` directory:

```powershell
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive documentation is
at `http://127.0.0.1:8000/docs`.

### Frontend

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. The frontend connects to
`http://127.0.0.1:8000/api` by default. Set `VITE_API_BASE_URL` to use a
different API base URL.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Backend health and environment |
| `GET` | `/api/models` | Supported algorithms |
| `GET` | `/api/options` | Valid difficulties, formats, and sections |
| `POST` | `/api/notes/generate` | Generate validated study notes |
| `POST` | `/api/notes/export` | Return supplied notes as a PDF or Markdown file |

Example request to `POST /api/notes/generate`:

```json
{
  "algorithm": "logistic_regression",
  "difficulty": "intermediate",
  "notes_format": "detailed",
  "optional_sections": ["formulas", "examples"]
}
```

The response contains the generated notes and the selected options:

```json
{
  "notes": "Generated Markdown study notes...",
  "algorithm": "logistic_regression",
  "difficulty": "intermediate",
  "notes_format": "detailed"
}
```

For export, send `{"content": "...", "export_format": "pdf"}` or use
`"markdown"`; the API responds with a downloadable file.

## Tests and production build

Run the backend tests:

```powershell
cd backend
pytest
```

Build the frontend:

```powershell
cd frontend
npm ci
npm run build
```

## Prompt evaluation and recorded output

The [evaluation protocol](backend/evaluation/README.md) compares a basic prompt
with the adaptive product prompt across six algorithms and three difficulty
levels (18 cases; 36 generations per full run). A run writes JSON measurements,
a measurements CSV, and a blank human-review annotation CSV beneath
`backend/evaluation/results/`. Offline aggregation can also produce comparison
CSVs and charts. These generated run files are ignored by Git; the checked-in
summary is in [`backend/evaluation/REPORT.md`](backend/evaluation/REPORT.md).

The recorded full run used Groq model `openai/gpt-oss-120b`. On that run,
adaptive prompting had higher measured concept coverage (100% for both
variants), difficulty-cue alignment (66.67% vs. 44.44%), and formula coverage
(91.67% vs. 86.11%) than the basic prompt. Average latency was 11.15 s for the
adaptive prompt and 8.85 s for the basic prompt. These are measurements from a
single run, not a general performance guarantee. Correctness was not scored;
the evaluation requires blinded human review and does not infer correctness
from automatic metrics.

To run the evaluation, install its optional chart dependency and configure a
provider key in `backend/.env`:

```powershell
cd backend
python -m pip install -r evaluation/requirements-eval.txt
python scripts/run_evaluation.py --provider groq --model openai/gpt-oss-120b
```

Choose `--provider gemini` and the desired `--model` to use Gemini. Use
`--case-limit 1` for a two-generation smoke run. See the protocol document for
review and aggregation instructions.
