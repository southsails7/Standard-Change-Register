# CI/CD and deployment

This matches the pipeline diagram in
[`architecture/deployment.png`](architecture/deployment.png).

## Pipelines

### CI: `.github/workflows/ci.yml` (every pull request and push)

| Job | Steps | Fails when |
|---|---|---|
| `backend` | Python 3.12 → `pip install` → `black --check` → `flake8` → `pytest --cov --cov-fail-under=80` (also JSON and JUnit reports) → coverage table on the run summary → upload `backend-coverage` artefact | Formatting, lint, a test, or coverage < 80% |
| `frontend` | Node 26 → `npm ci` → `npm run lint` → `npm run format:check` → `npx tsc --noEmit` → `npm run test:coverage` → coverage table on the run summary → upload `frontend-coverage` artefact → `npm run build` | Lint, formatting, types, a test, coverage < 80% (lines, branches, functions or statements), or the build |
| `e2e-accessibility` | Build the image → generate random demo passwords (masked) → run the container in production mode → wait for `/api/health` → check the SPA is served → install Playwright and Chromium → run `e2e/tests` (workflows, axe on every route in light and dark mode at 1280 px and 320 px, keyboard-only) → results on the run summary → upload `playwright-report` (HTML report, plus traces and screenshots of any failure) | The container does not become healthy, any end-to-end test fails, or axe finds any WCAG 2.2 AA violation |
| `docker` | Runs after the three jobs above: multi-stage build with Buildx → Trivy scan | Any **CRITICAL** vulnerability that has a fix |

### CD: `.github/workflows/cd.yml` (after CI succeeds on a push to `main`)

1. Build the image and push it to `ghcr.io/<owner>/<repo>` (lower case), tagged
   with the commit SHA and `latest`. The SHA is baked in as `APP_VERSION`.
2. `POST` the Render deploy hook, with `imgURL` set to the SHA-tagged image.
3. Smoke test `GET /api/health` every 10 seconds for up to 3 minutes. It passes
   only when the response has `"status": "ok"` **and** the new commit SHA as its
   `version`, so it cannot pass against the previous deployment.

Permissions follow least privilege. Workflows default to `contents: read`
(CI) or none (CD), and only the CD job gets `packages: write`. Every
third-party action is pinned to a full commit SHA.

## Container start-up

`backend/entrypoint.sh` runs on every container start:

1. `alembic upgrade head`: creates or updates the schema
2. `python seed.py`: inserts demo data only if the database has no users
3. `exec gunicorn --config gunicorn.conf.py wsgi:app`

Render's free tier has an ephemeral filesystem, so the database is recreated
and re-seeded on every restart.

## One-off setup (repository owner)

Do these in order. Nothing here can be done from the code.

### 1. Merge Phase 1 to `main` through a pull request

CD builds and pushes the first image. The deploy step is skipped with a warning
because `RENDER_DEPLOY_HOOK_URL` does not exist yet. This is expected.

### 2. Make the GHCR package public

GitHub → your profile → **Packages** → `standard-change-register` →
**Package settings** → **Change visibility** → **Public**.
Render's free tier can then pull the image without credentials. (Alternatively,
keep it private and add a GitHub personal access token with `read:packages` as a
registry credential in Render.)

### 3. Create the Render web service

Render dashboard → **New** → **Web Service** → **Existing image**:

| Setting | Value |
|---|---|
| Image URL | `ghcr.io/southsails7/standard-change-register:latest` |
| Instance type | Free |
| Region | Frankfurt (closest to the UK) |
| Health check path | `/api/health` |

Environment variables on Render:

| Variable | Value |
|---|---|
| `SECRET_KEY` | A long random string, for example from `python -c "import secrets; print(secrets.token_hex(32))"` |
| `FLASK_ENV` | `production` |
| `DEMO_ENGINEER_PASSWORD` | Password for Alice W, the engineer (choose your own; not the development default) |
| `DEMO_REVIEWER_PASSWORD` | Password for Bob W, the reviewer |
| `DEMO_REVIEWER2_PASSWORD` | Password for Charlie W, the second reviewer (added in Phase 4) |
| `DEMO_ADMIN_PASSWORD` | Password for Eve W, the admin |

**Add all four `DEMO_*_PASSWORD` variables before deploying.** Without them
the seed step fails and the container does not start. `DEMO_REVIEWER2_PASSWORD`
is new in Phase 4: add it on Render before merging Phase 4, because Render's
disk is wiped on every deploy, so the seed runs again. Render sets `PORT`
itself.

### 4. Connect GitHub to Render

- Render → service → **Settings** → **Deploy Hook**: copy the URL.
- GitHub → repository → **Settings** → **Secrets and variables** → **Actions**:
  - **Secret** `RENDER_DEPLOY_HOOK_URL` = the deploy hook URL.
  - **Variable** (Variables tab) `RENDER_APP_URL` = the service URL, for example
    `https://standard-change-register-latest.onrender.com` (sign in at `https://standard-change-register-latest.onrender.com/login`).
- Re-run the last CD workflow (Actions → CD → **Re-run jobs**). It should end
  with "Smoke test passed".

### 5. Environment and branch protection

- **Settings → Environments → New environment** `production` (the CD job uses
  it). Optionally restrict it to the `main` branch.
- **Settings → Branches → Add branch ruleset** (or classic protection rule) for
  `main`:
  - Require a pull request before merging, with **1 approval**.
  - Require status checks to pass, and select these checks (they appear after
    the first CI run): `Backend (black, flake8, pytest ≥ 80%)`,
    `Frontend (ESLint, tsc, Vitest, build)`,
    `End-to-end and accessibility (Playwright + axe)`, and
    `Docker build + Trivy scan`.
  - Require branches to be up to date before merging.
  - Block force pushes.

  If you are the only contributor, GitHub will not let you approve your own pull
  request. Either add a reviewer (for example your tutor or a teammate) or allow
  administrators to bypass the rule, and say which you did in the report.

### Secrets and variables summary

| Name | Kind | Where | Used by |
|---|---|---|---|
| `RENDER_DEPLOY_HOOK_URL` | Secret | GitHub Actions | CD: trigger the deploy |
| `RENDER_APP_URL` | Variable | GitHub Actions | CD: smoke test |
| `SECRET_KEY` | Env var | Render | Flask sessions and CSRF |
| `DEMO_*_PASSWORD` (4) | Env var | Render | Seeded demo account passwords |
| `GITHUB_TOKEN` | Automatic | GitHub | CD: push to GHCR |
