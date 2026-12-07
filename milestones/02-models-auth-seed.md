# Milestone 2: Models, migrations, seed data and authentication

**Date:** 2026-12-07
**Branch:** `feat/models`
**Status:** Complete. Merged, tagged `0.0.2` and deployed to Render, with the
three `DEMO_*_PASSWORD` variables set (see [`docs/CI_CD.md`](../docs/CI_CD.md)).

## What was built

- **Data model** (`backend/app/models/`): the six ERD tables plus the lockout
  columns (D13), CHECK constraints generated from enums, indexes, a constraint
  naming convention and a `UTCDateTime` column type. Details are in
  [`docs/DATABASE.md`](../docs/DATABASE.md).
- **Migration** `0001` (Alembic): self-contained, and includes triggers that
  make `audit_logs` insert-only on SQLite and Postgres.
- **Seed data** (`app/seed/`, `seed.py`): 3 users (Alice W, Bob W, Eve W), 3 products, 7 catalogue
  entries and 12 change requests in every stored status, with reviews and an
  audit trail. It runs only on an empty database. The container now runs
  migrate → seed → Gunicorn.
- **Layering:** repositories (`Protocol` + SQLAlchemy implementations) →
  services (domain exceptions, unit of work, injected clock and password
  hasher) → routes with Pydantic schemas. `AuditService` is the only audit
  writer.
- **Authentication (US1):** `POST /api/auth/login`, `POST /api/auth/logout`,
  `GET /api/auth/me`, `GET /api/auth/csrf`. It provides:
  - scrypt hashes;
  - a 30-minute rolling session in an HttpOnly, SameSite=Lax cookie (Secure in production);
  - CSRF tokens in a header;
  - lockout for 15 minutes after 5 failed attempts;
  - a generic failure message;
  - audit and log entries for every outcome.
- **Roles:** the `role_required(...)` decorator returns 401 when signed out
  and 403 for the wrong role, and logs refusals.
- **Errors and validation:** one JSON envelope for every error. Pydantic
  validation messages are turned into plain English per field. CSRF failures
  return `400 CSRF_FAILED`.
- **Logging:** each log line carries the request ID and the signed-in user ID.
  Passwords and session tokens are never logged.
- **Front end:**
  - API client with CSRF handling and the `ApiError` envelope;
  - `useCurrentUser`, `useLogin` and `useLogout` hooks;
  - a global 401 handler;
  - a `RequireAuth` route guard;
  - the sign in page (react-hook-form + zod, a GOV.UK-style error summary,
    `aria-invalid`/`aria-describedby`, paste allowed);
  - an app bar with role chip, initials and Sign out;
  - sign-in and sign-out confirmations (US10).

## Verification (run locally on 2026-12-07)

| Check | Result |
|---|---|
| `black --check .`, `flake8` (now including migrations) | Pass |
| `pytest --cov --cov-fail-under=80` | 127 passed, 98% coverage |
| `alembic upgrade head`, `downgrade base`, `check` | Clean (also covered by tests) |
| `npm run lint`, `npm run format:check`, `npx tsc --noEmit` | Pass |
| `npm test` | 18 passed |
| `npm run build` | Pass |
| `docker compose up --build` | Migrates, seeds ("3 users, 3 products, 7 standard changes, 12 change requests"), serves; sign-in works; after a restart the seed is skipped |
| Manual API smoke test | CSRF required; 422 field messages; generic 401; cookie HttpOnly, SameSite=Lax, 30 minutes; logout ends the session |

## UI at the start and end of the phase

Captured with `e2e/capture-screenshots.mjs` (Playwright driving Chrome) against a Docker build of the phase's code with the seeded demo data.

### Start

The end state of Phase 1 (tag `0.0.1`): the hello world page.

![Hello world page calling `/api/health` and announcing the result](screenshots/phase-1/01-hello-world-health-check.png)
*Hello world page calling `/api/health` and announcing the result*


![Custom "Page not found" page for unknown routes](screenshots/phase-1/02-page-not-found.png)
*Custom "Page not found" page for unknown routes*


### End

![Sign in page](screenshots/phase-2/01-sign-in.png)
*Sign in page*


![Error summary linking to each invalid field, with inline messages](screenshots/phase-2/02-sign-in-error-summary.png)
*Error summary linking to each invalid field, with inline messages*


![Generic message for a wrong email or password (no account enumeration)](screenshots/phase-2/03-sign-in-wrong-details.png)
*Generic message for a wrong email or password (no account enumeration)*


![Signed in: confirmation toast, role chip, initials and Sign out (US10)](screenshots/phase-2/04-signed-in-home.png)
*Signed in: confirmation toast, role chip, initials and Sign out (US10)*


![Sign-out confirmation](screenshots/phase-2/05-signed-out-confirmation.png)
*Sign-out confirmation*


![Sign in page reflowed at 320 px wide (WCAG 1.4.10)](screenshots/phase-2/06-sign-in-320px.png)
*Sign in page reflowed at 320 px wide (WCAG 1.4.10)*

## Retrospective

**What went well**
- Copying a migrated template database for each test kept 127 tests (and
  later 288) fast while still running against real SQLite with triggers.
- One error envelope and plain-English field messages from the start meant the
  front end's error summary needed no special cases.
- Authentication was covered end to end (lockout, CSRF, session expiry, audit)
  at 98% coverage before any feature was built on it.

**What I'd change**
- Update the pipeline in the same change as the config. The required
  `DEMO_*_PASSWORD` variables were added to the app but not to `ci.yml`, so CI
  failed after the push.
- Agree the demo personas before writing the seed. Renaming to three users
  (Alice, Bob and Eve W) and moving everything to `@standardchangeregister.com`
  touched seed data, tests and docs after the build was finished.
- Read the user stories against the role model earlier: the US6 conflict (a
  reviewer can never raise a request) was only spotted while building.

## Open question

US6 / rule 5 say a reviewer cannot review their own request, but only
engineers can create requests and each user has one role, so the situation
cannot currently arise. To be decided before Phase 4.

## Next

Phase 3: change request create, edit, submit, risk classification (strategy)
and implement, with audit entries.
