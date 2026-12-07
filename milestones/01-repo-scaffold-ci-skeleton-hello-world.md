# Milestone 1: Repo scaffold, CI skeleton, hello world SPA

**Date:** 2026-12-07
**Status:** Complete. CI and CD are green, and the app is deployed to Render;
the smoke test confirms the deployed commit SHA. Setup steps are in
[`docs/CI_CD.md`](../docs/CI_CD.md).

## What was built

- **Back end** (`backend/`): Flask app factory (`create_app`) with:
  - environment-based config that fails safe to production;
  - SQLAlchemy engine and a request-scoped session (`database.py`);
  - a composition root for dependency injection (`container.py`);
  - central logging to stdout plus a rotating file, with request and user IDs;
  - a JSON error envelope and handlers;
  - request-ID and security-header middleware;
  - SPA static serving with fallback.

  `GET /api/health` is the first route, built through all the layers:
  route → `HealthService` → `HealthRepository` → `SELECT 1`.
- **Front end** (`frontend/`): Vite + React 19 + TypeScript (strict), MUI 9 with a
  custom theme, React Router 7 and TanStack Query. It has a hello world page that
  calls `/api/health` and announces the result, and a "Page not found" page. Each
  page sets its own `<title>`, and the page has `lang="en-GB"`.
- **Container:** multi-stage `Dockerfile` (Node 26 build → `python:3.12-slim` +
  Gunicorn, non-root user, `HEALTHCHECK`) and `docker-compose.yml`.
- **CI/CD:** `ci.yml` (backend, frontend and e2e-accessibility in parallel, then
  Docker build + Trivy) and `cd.yml` (GHCR push → Render deploy hook → smoke test
  that checks the commit SHA).
- **Quality:** black, flake8, ESLint, Prettier and tsc, run by pre-commit hooks.

## Verification (run locally on 2026-12-07)

| Check | Result |
|---|---|
| `black --check .`, `flake8` | Pass |
| `pytest --cov --cov-fail-under=80` | 36 passed, 96% coverage |
| `npm run lint`, `npm run format:check`, `npx tsc --noEmit` | Pass |
| `npm test` | 3 passed |
| `npm run build` | Pass |
| All pre-commit hooks on all new files | Pass |
| Flask serving the build: `/`, `/requests`, `/api/health`, `/api/nope` | 200 HTML, 200 HTML, 200 JSON, 404 JSON envelope |
| Docker image build and run | Passes in CI (`e2e-accessibility` and `docker` jobs, Trivy scan) |
| Render deployment | Live; CD smoke test passes |

## UI at the start and end of the phase

Captured with `e2e/capture-screenshots.mjs` (Playwright driving Chrome) against a Docker build of the phase's code with the seeded demo data.

### Start

There was no UI: the phase began with an empty repository.

### End

![Hello world page calling `/api/health` and announcing the result](screenshots/phase-1/01-hello-world-health-check.png)
*Hello world page calling `/api/health` and announcing the result*


![Custom "Page not found" page for unknown routes](screenshots/phase-1/02-page-not-found.png)
*Custom "Page not found" page for unknown routes*

## Retrospective

**What went well**
- Building `/api/health` through every layer (route → service → repository →
  database) on day one proved the architecture and the dependency injection
  before any feature depended on them.
- CI and CD were green from the first phase, and the smoke test checks the
  deployed commit SHA, so a stale deployment cannot pass silently.

**What I'd change**
- Agree the versioning and changelog at the start. A stray `1.0.0` tag was
  created, and the changelog was only added after `0.0.1` was tagged.
- Settle line endings for every tool up front. `.gitattributes` was set, but
  Prettier's `endOfLine` was not, which broke the pre-commit hook on Windows
  two phases later.

## Next

Phase 2: models, Alembic migrations and triggers, seed data, authentication and
sessions, roles, lockout, and full validation errors.
