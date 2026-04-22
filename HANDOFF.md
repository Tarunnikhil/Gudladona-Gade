# Career Copilot — Project Handoff

**Repo:** https://github.com/Tarunnikhil/Gudladona-Gade  
**Built by:** Nikhil Gudladona  
**Stack:** Python (FastAPI) backend + Next.js 16 frontend  
**AI:** Anthropic Claude API (Haiku for scoring, Sonnet for resume tailoring)

---

## What This Product Does

Career Copilot is an AI-powered job matching tool. A user uploads their resume, picks their target roles and locations, and the app:

1. Searches 30 real company job boards (Greenhouse + Lever APIs — no scraping, all public)
2. Filters jobs by role title, location, and work authorization (e.g. drops jobs that say "no sponsorship" for F1 visa users)
3. Scores each surviving job against the user's profile using Claude Haiku (0–100)
4. Keeps only jobs scoring ≥ 55
5. For the top 10, tailors the user's resume to each job using Claude Sonnet
6. Returns everything to the frontend: score, reasoning, skill gaps, and a job-specific resume

The key insight: most job apps are wasted effort. We pre-filter aggressively so the user only sees and applies to roles they can actually get.

---

## Repo Structure

```
career-copilot/
├── .env                        # API key (NOT committed — each dev needs their own)
├── .env.example                # Template: ANTHROPIC_API_KEY=your_key_here
├── requirements.txt            # Python dependencies
├── profiles/                   # User data (gitignored — not in repo)
│   └── {email}/
│       ├── profile.yaml        # User preferences saved on onboard
│       └── resume.pdf          # Uploaded resume file
│
├── skills/
│   ├── score-job/
│   │   └── score.py            # Claude Haiku: scores a job 0-100 against a profile
│   └── tailor-resume/
│       └── tailor.py           # Claude Sonnet: rewrites resume bullets for a specific JD
│
├── src/
│   ├── api.py                  # FastAPI app — all HTTP endpoints
│   ├── pipeline.py             # Orchestrator: run_pipeline + find_and_match_jobs
│   └── job_search.py           # Fetches jobs from Greenhouse + Lever APIs
│
└── frontend/
    ├── app/
    │   ├── page.tsx            # Landing page (/)
    │   ├── onboard/page.tsx    # Onboarding form (/onboard)
    │   └── dashboard/page.tsx  # Job matches dashboard (/dashboard)
    ├── components/ui/          # shadcn/ui components
    └── lib/utils.ts
```

---

## How to Run Locally

### Prerequisites
- Python 3.12
- Node.js 18+ (use nvm on Linux/WSL — see note below)
- An Anthropic API key (get one at console.anthropic.com)

### Backend setup

```bash
cd career-copilot

# Create virtual environment
python3.12 -m venv venv --without-pip
curl https://bootstrap.pypa.io/get-pip.py | venv/bin/python3.12

# Activate it
source venv/bin/activate   # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Add your API key
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env

# Start the API server
python -m src.api
# Runs at http://localhost:8000
```

### Frontend setup

```bash
cd career-copilot/frontend

# Install dependencies
npm install

# Start dev server
npm run dev
# Runs at http://localhost:3000
```

### WSL2 note (Windows users)
Windows Node.js bleeds into WSL2's PATH. Use nvm to install a Linux-native Node:
```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
source ~/.bashrc
nvm install --lts
```

---

## API Endpoints

### `POST /api/onboard`
Saves user profile. Accepts multipart form data.

**Fields:**
| Field | Type | Description |
|---|---|---|
| full_name | string | User's full name |
| email | string | Used as the unique username/profile ID |
| resume | file | .pdf or .docx |
| job_title | string | Legacy single role field |
| work_auth | string | One of: US_Citizen_GreenCard, F1_OPT, H1B, Requires_Sponsorship |
| target_roles | string | JSON array e.g. `["Software Engineer","Backend Engineer"]` |
| locations | string | JSON array e.g. `["Remote","United States"]` |
| filter_no_sponsorship | string | "true" or "false" |
| filter_citizenship_only | string | "true" or "false" |

**Returns:** `{ "status": "ok", "username": "user@email.com" }`

---

### `POST /api/match`
Runs the full pipeline for a user.

**Body:** `{ "username": "user@email.com" }`

**Returns:**
```json
{
  "total_jobs_searched": 45,
  "jobs_above_threshold": 12,
  "matches": [
    {
      "job": {
        "company": "Stripe",
        "title": "Software Engineer",
        "location": "Remote",
        "url": "https://boards.greenhouse.io/...",
        "description": "...",
        "source": "greenhouse",
        "posted_date": "2025-04-01T00:00:00Z"
      },
      "score": 87,
      "category": "high_match",
      "reasoning": "Strong Python and API experience...",
      "skill_gaps": ["Go", "Kafka"],
      "tailored_resume": {
        "full_name": "Nikhil Gudladona",
        "email": "...",
        "phone": "...",
        "summary": "...",
        "experience": [...],
        "skills": { "languages": [...], "frameworks": [...], "databases": [...], "tools": [...] },
        "education": [...],
        "changes_made": [...]
      }
    }
  ]
}
```

Score categories:
- `high_match` — score ≥ 70
- `medium_match` — score 55–69
- `skill_gap` — score 40–54 (filtered out, not returned)
- `skip` — score < 40 (filtered out)

---

### `GET /api/health`
Returns `{ "status": "ok" }`. Used to check if backend is running.

---

## Key Files Explained

### `skills/score-job/score.py`
Uses **Claude Haiku 4.5** (fast, cheap) to score a job description against a user profile.

- Input: `job_description: str`, `profile: dict`
- Output: `{ score: int, category: str, reasoning: str, skill_gaps: list }`
- Scoring weights in prompt: work auth mismatch (–45 pts) > skill gaps (–8–12 pts each) > experience (–10–20) > location (–5)
- Returns JSON — includes fence-stripping logic because Claude sometimes wraps JSON in markdown code blocks

### `skills/tailor-resume/tailor.py`
Uses **Claude Sonnet 4.6** (higher quality) to rewrite resume bullets for a specific job.

- Input: `job_description: str`, `profile: dict`
- Output: Full structured resume JSON with `changes_made` list explaining each rewrite
- Rules enforced in system prompt: never fabricate metrics, mirror JD keywords, preserve voice

### `src/job_search.py`
Fetches real job listings from public APIs. No scraping, no keys needed.

**Greenhouse API** (20 companies): `GET https://boards-api.greenhouse.io/v1/boards/{company}/jobs`
- Returns job list (title + location, no description)
- For jobs that survive role/location filtering, fetches full description: `GET /v1/boards/{company}/jobs/{id}`

**Lever API** (10 companies): `GET https://api.lever.co/v0/postings/{company}`
- Returns full job data including description in one call

**Companies searched:**

Greenhouse: stripe, airbnb, databricks, figma, ramp, mercury, vercel, openai, canva, plaid, instacart, doordash, affirm, coinbase, twilio, hashicorp, mongodb, elastic, confluent, snowflake

Lever: anthropic, airtable, retool, brex, checkr, gusto, lattice, carta, benchling, anduril

**Filtering pipeline:**
1. Fetch all listings in parallel (15 workers)
2. Filter by role — job title must contain any significant word from target_roles
3. Filter by location — matches "Remote", "United States", or custom city substrings
4. Fetch Greenhouse descriptions in parallel (10 workers) for survivors only
5. Drop jobs with "no sponsorship" phrases if `filter_no_sponsorship = true`
6. Drop jobs with citizenship/clearance requirements if `filter_citizenship_only = true`

### `src/pipeline.py`
Two main functions:

**`run_pipeline(job_description, username)`** — single JD mode (original, used for testing)

**`find_and_match_jobs(username)`** — full auto mode:
- Calls `search_jobs(profile)` to get filtered job list
- Scores all jobs in parallel (ThreadPoolExecutor, 10 workers)
- Keeps score ≥ 55, sorts descending, takes top 10
- Tailors resumes for top 10 in parallel (5 workers)
- Returns combined results dict

### `src/api.py`
FastAPI app. CORS is configured for `http://localhost:3000`.

Uses `python-multipart` for file upload handling (`UploadFile`, `Form`).
Profile YAML is saved at `profiles/{email}/profile.yaml`.

---

## Frontend Pages

### `/` — Landing page
Static. Big headline + "Get Started" button → `/onboard`.

### `/onboard` — Onboarding form
Client component. Collects user info and POSTs multipart to `/api/onboard`.
Stores returned `username` (the email) in `localStorage`.
Redirects to `/dashboard` on success.

Current fields: full name, email, resume upload, job title, work auth dropdown.

**TODO (partially built, was interrupted):** Multi-select chip inputs for target roles and locations, work auth smart toggles for sponsorship filters.

### `/dashboard` — Job matches
Client component. On load, reads `username` from localStorage and calls `POST /api/match`.
Shows loading state while pipeline runs (~30–90 seconds depending on job count).
Left panel: job cards with score badge and skill tags.
Right panel: tailored resume preview for selected job.

---

## What's In Progress (was building when we paused)

The following changes were designed but not yet written to disk:

**`src/api.py`** — needs update:
- `MatchRequest` model → only `username` field (remove `job_description`)
- `POST /api/match` → call `find_and_match_jobs(username)` instead of `run_pipeline`
- `POST /api/onboard` → accept new fields: `target_roles`, `locations`, `filter_no_sponsorship`, `filter_citizenship_only`

**`frontend/app/onboard/page.tsx`** — needs update:
- Replace single job title input with multi-select chip input for target roles
- Add multi-select chip input for locations (Remote, United States, India, Canada, Europe, or custom)
- Change work auth dropdown to 4 options: US Citizen/Green Card, F1 OPT/STEM OPT, H1B, Requires Sponsorship
- Add two toggle switches: "Hide jobs requiring US citizenship" and "Hide jobs that say no sponsorship"
- Smart defaults: non-citizens get both toggles ON automatically

**`frontend/app/dashboard/page.tsx`** — needs update:
- Auto-call `/api/match` on page load (remove manual "Find My Matches" button)
- Show "Searching 30 companies..." loading message
- Display real API results (top 10 matches) as job cards
- Show stats: "Total searched: X • Matches found: Y"
- Add "Refresh Matches" button

---

## Environment Variables

```
ANTHROPIC_API_KEY=sk-ant-...    # Required. Get from console.anthropic.com
```

The `.env` file is gitignored. Each developer needs their own key. Never commit it.

---

## Costs (Anthropic API)

Each full pipeline run (`/api/match`) calls Claude:
- **Scoring**: ~1 Haiku call per job that survives filtering. At typical volumes (20–80 jobs), ~$0.01–0.05 per run.
- **Tailoring**: 10 Sonnet calls for the top 10 jobs. Sonnet is ~15× more expensive than Haiku. Roughly ~$0.10–0.30 per run.

Total cost per user per search: roughly **$0.15–0.35**. Keep this in mind for pricing.

---

## Git Workflow for Co-Founders

```bash
# Start of each session
git pull origin master

# Make your changes, then commit
git add -p                        # review changes before staging
git commit -m "short description"
git push origin master

# For bigger features, use a branch
git checkout -b feature/your-feature
# ... work, commit ...
git push origin feature/your-feature
# Open a Pull Request on GitHub to review before merging
```

**Never commit:**
- `.env` (API keys)
- `profiles/` (user data)
- `venv/` (Python environment)
- `frontend/node_modules/`

All of these are in `.gitignore`.
