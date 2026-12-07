# Standard Change Register

[![CI](https://github.com/southsails7/Standard-Change-Register/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/southsails7/Standard-Change-Register/actions/workflows/ci.yml)
[![Live demo](https://img.shields.io/badge/live%20demo-Render-46e3b7)](https://standard-change-register-latest.onrender.com/login)
![WCAG 2.2 AA: axe clean](https://img.shields.io/badge/WCAG%202.2%20AA-axe%20clean-brightgreen)
<!-- badges:start -->
![tests: 589 passed](https://img.shields.io/badge/tests-589%20passed-brightgreen) ![back-end coverage: 99%](https://img.shields.io/badge/back--end%20coverage-99%25-brightgreen) ![front-end coverage: 96%](https://img.shields.io/badge/front--end%20coverage-96%25-brightgreen)
<!-- badges:end -->

**Live app: [standard-change-register-latest.onrender.com/login](https://standard-change-register-latest.onrender.com/login)**

A proof-of-concept web application that removes unnecessary security assurance
for low-risk production changes. Engineers raise change requests; a change that
matches an active entry in a pre-approved **standard change catalogue** is
classified low risk and approved automatically, while anything else goes to a
**Security Reviewer**. Every action is written to an insert-only audit log.

> **Status:** Phase 6 of 7 built. Change requests with automatic risk
> classification, the security review queue, admin management of products and
> the catalogue, the audit log with CSV export, dashboard counts with search
> and filters, a navigation drawer, dark mode and an accessibility statement. See [`milestones/`](milestones/) and
> [`CHANGELOG.md`](CHANGELOG.md).

| Page | Who | What |
|---|---|---|
| `/requests` | Everyone | Status count cards, search and filters, and the paged list (engineers see their own) |
| `/requests/new`, `/requests/<id>` | Engineers and reviewers raise; everyone views | Raise, edit, submit and implement a change |
| `/review` | Reviewers | Review queue and approve/reject panel |
| `/catalogue` | Engineers and reviewers | Read-only standard change catalogue |
| `/admin/products`, `/admin/catalogue` | Admins | Add, edit, deactivate and reactivate |
| `/admin/audit` | Admins | Audit log with filters and CSV download |
| `/accessibility` | Everyone (no sign-in needed) | Accessibility statement (WCAG 2.2 AA) |

Every page has a **Dark mode** button in the app bar; the app follows your
device's setting until you choose.

## Live demo

The app runs on Render at **<https://standard-change-register-latest.onrender.com/login>**.

- It is on Render's free tier, so after a quiet spell the first request can
  take about a minute while the service wakes up.
- Sign in with one of the [demo accounts](#demo-accounts). The production
  passwords are set as Render environment variables and are not published in
  this repository; the development passwords in the table only work locally.
- `GET https://standard-change-register-latest.onrender.com/api/health` shows the deployed version (the commit SHA).
- Each push to `main` that passes CI is deployed automatically (see
  [Deployment](#deployment)).

## Test coverage

Every pull request must pass all of these in CI before it can be merged. Back
end and front end both **fail CI below 80% coverage**.

<!-- coverage:start -->
![tests: 589 passed](https://img.shields.io/badge/tests-589%20passed-brightgreen) ![back-end coverage: 99%](https://img.shields.io/badge/back--end%20coverage-99%25-brightgreen) ![front-end coverage: 96%](https://img.shields.io/badge/front--end%20coverage-96%25-brightgreen)

| Suite | Tests | Lines | Branches | Functions | CI gate |
|---|---|---|---|---|---|
| Back end (pytest: unit + integration) | 414 passed | ✅ 99.5% (2170/2182) | ✅ 96.6% (228/236) | – | Total (lines + branches) ≥ 80% |
| Front end (Vitest + Testing Library) | 146 passed | ✅ 96.3% (624/648) | ✅ 90.0% (440/489) | ✅ 95.3% (262/275) | Lines, branches, functions and statements ≥ 80% |
| End to end (Playwright: workflows, axe WCAG 2.2 AA, keyboard) | 29 passed | – | – | – | Every test passes |

_Last updated 07 December 2026 from a full local run (`python scripts/coverage_summary.py --update-readme`). Every CI run publishes the same table on its summary page._
<!-- coverage:end -->

- **What each test proves:** [`docs/TEST_PLAN.md`](docs/TEST_PLAN.md) maps
  every test file to the user stories (US1–US10) and the expected result.
- **Reports for each CI run:** open a run on the
  [Actions tab](https://github.com/southsails7/Standard-Change-Register/actions/workflows/ci.yml).
  The summary page shows this table for that commit, and the artefacts
  contain the HTML coverage reports (`backend-coverage`, `frontend-coverage`)
  and the Playwright report (`playwright-report`).

## Architecture

One Docker container runs Gunicorn + Flask. Flask serves the built React app as
static files (single origin, no CORS) and a JSON API under `/api`.

```
React SPA (MUI) ──fetch JSON, same origin──▶ Flask blueprints (HTTP only)
                                               │ Pydantic schemas (validation)
                                               │ Services (business rules)
                                               │ Repositories (all SQLAlchemy)
                                               ▼ SQLAlchemy models + Alembic ─▶ SQLite
Cross-cutting: logging, auth, CSRF, error handlers
```

Design diagrams are in [`docs/architecture/`](docs/architecture/) and the
wireframes in [`docs/frontend/`](docs/frontend/). Design decisions are recorded
in [`docs/DECISIONS.md`](docs/DECISIONS.md).

| Folder | Contents |
|---|---|
| `backend/` | Flask app (`app/`), tests, Gunicorn config, container entrypoint |
| `frontend/` | React + TypeScript (Vite, MUI) single-page app and its tests |
| `.github/workflows/` | CI (`ci.yml`) and CD (`cd.yml`) pipelines |
| `docs/` | Design artefacts, decisions, API, CI/CD and test documentation |
| `milestones/` | One summary per completed phase |

## Run with Docker (recommended)

Requires Docker Desktop.

```bash
docker compose up --build
```

Open <http://localhost:8000>. Health check: <http://localhost:8000/api/health>.

## Run without Docker

Requires Python 3.12 and Node.js 26 (LTS).

**Back end** (from `backend/`):

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows (Git Bash: source .venv/Scripts/activate)
# source .venv/bin/activate       # macOS / Linux
pip install -r requirements-dev.txt
FLASK_ENV=development flask --app wsgi run      # http://127.0.0.1:5000
```

In PowerShell set the variable first: `$env:FLASK_ENV = "development"`.

**Front end** (from `frontend/`, in a second terminal):

```bash
npm ci
npm run dev                        # http://localhost:5173 (proxies /api to Flask)
```

To have Flask serve the front end itself instead (as in production), run
`npm run build` and open <http://127.0.0.1:5000>.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `FLASK_ENV` | `production` | `development`, `testing` or `production`. Only `development` allows insecure defaults. |
| `SECRET_KEY` | *(required in production)* | Signs session cookies and CSRF tokens. Development has a fixed local default. |
| `DATABASE_URL` | `sqlite:///backend/instance/app.db` (Docker: `sqlite:////app/instance/app.db`) | SQLAlchemy database URL. A Postgres URL also works. |
| `STATIC_DIR` | `frontend/dist` (Docker: `/app/static`) | Folder containing the built React app. |
| `LOG_LEVEL` | `INFO` (`DEBUG` in development) | Python logging level. |
| `LOG_DIR` | `backend/logs` (Docker: `/app/logs`) | Folder for the rotating `app.log`. |
| `APP_VERSION` | `dev` | Version shown by `/api/health`; CI sets it to the commit SHA. |
| `PORT` | `10000` | Port Gunicorn listens on (set by Render). |
| `WEB_CONCURRENCY` | `2` | Number of Gunicorn worker processes. |

| `DEMO_ENGINEER_PASSWORD` | `Engineer-demo-1` in development; **required in production** | Password for the seeded engineer, Alice W. |
| `DEMO_REVIEWER_PASSWORD` | `Reviewer-demo-1` in development; **required in production** | Password for the reviewer, Bob W. |
| `DEMO_REVIEWER2_PASSWORD` | `Reviewer-demo-2` in development; **required in production** | Password for the second reviewer, Charlie W. |
| `DEMO_ADMIN_PASSWORD` | `Admin-demo-1` in development; **required in production** | Password for the admin, Eve W. |

The demo passwords are only read when the database is first seeded. In
production the seed stops with an error naming any variable that is missing.

## Demo accounts

All data is fictional. The passwords below are the **development defaults**
(used by `docker compose up`); the deployed demo uses the values set on Render.

| Name | Email | Role | Development password |
|---|---|---|---|
| Alice W | `alice.w@standardchangeregister.com` | Engineer | `Engineer-demo-1` |
| Bob W | `bob.w@standardchangeregister.com` | Security Reviewer | `Reviewer-demo-1` |
| Charlie W | `charlie.w@standardchangeregister.com` | Security Reviewer | `Reviewer-demo-2` |
| Eve W | `eve.w@standardchangeregister.com` | Admin | `Admin-demo-1` |

Five wrong passwords in a row lock an account for 15 minutes. Restart the
container with a fresh volume (`docker compose down -v`) to reset the demo
data. The schema and seed data are described in [`docs/DATABASE.md`](docs/DATABASE.md).

## Tests and quality checks

| What | Command (directory) |
|---|---|
| Back-end tests + coverage (≥ 80%) | `pytest --cov --cov-report=json --junitxml=junit.xml --cov-fail-under=80` (`backend/`) |
| Python formatting | `black --check .` (`backend/`) |
| Python lint | `flake8` (`backend/`) |
| Front-end tests + coverage (≥ 80%) | `npm run test:coverage` (`frontend/`; `npm test` runs them without coverage) |
| Front-end lint / format / types | `npm run lint`, `npm run format:check`, `npx tsc --noEmit` (`frontend/`) |
| End-to-end, accessibility (axe) and keyboard tests | `npm ci`, then `BASE_URL=http://localhost:8000 PW_CHANNEL=chrome npx playwright test` (`e2e/`, against a running development container; `npx playwright show-report` opens the report) |
| Refresh the coverage table above | `python scripts/coverage_summary.py --update-readme` (repository root, after running the three suites) |

### Pre-commit hooks

The hooks in `.pre-commit-config.yaml` run black, flake8, ESLint, Prettier and
`tsc` before each commit. Install them once, from the repository root, after
setting up both the back end and the front end:

```bash
backend/.venv/Scripts/pre-commit install      # Windows
# backend/.venv/bin/pre-commit install        # macOS / Linux
pre-commit run --all-files                    # optional: check everything now
```

## Deployment

Pushes to `main` that pass CI are built into an image, pushed to GitHub
Container Registry and deployed to a Render free web service. The one-off setup
(Render service, secrets, branch protection) is described in
[`docs/CI_CD.md`](docs/CI_CD.md).

## Known limitations

- **Ephemeral database on Render's free tier.** The filesystem is reset on every
  restart or deploy, so the SQLite database is recreated and re-seeded at
  start-up. Data entered in the demo does not survive a restart.
- **Cold starts.** Free Render services sleep when idle; the first request can
  take up to a minute.
- **Simulated notifications.** Email notifications (a "Could" item) are only
  written to the log.
- **No single sign-on.** Out of scope ("Won't"); local accounts only.
- Not accredited for production use.
