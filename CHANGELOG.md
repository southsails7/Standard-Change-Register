# Changelog

All notable changes to the Standard Change Register are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Until 1.0.0 the API and database schema may change between minor versions.
Each phase's details are in [`milestones/`](milestones/), and the reasons for
each design choice are in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## [Unreleased]

Phases 3 and 4 (Phase 3 is merged but not yet tagged).

### Phase 4: security reviews

See [milestone 4](milestones/04-reviews.md).

#### Added

- Review API (US5, US6), reviewers only:
  - `GET /api/reviews/queue`: pending requests, oldest first, with
    `days_waiting` and `can_review` (false for your own requests);
  - `POST /api/change-requests/<id>/reviews`: approve, or reject with a
    comment (10–1000 characters, required to reject).
- A reviewer who tries to review their own request gets 403, and the attempt
  is audited as `REVIEW_BLOCKED` (rule 5).
- Two reviewers cannot both decide a request: the status check is part of the
  database update, so the second gets 409 and nothing is written (rule 7).
- Audit entries: `CR_APPROVED`, `CR_REJECTED` (with the comment) and `REVIEW_BLOCKED`.
- Change request detail offers `review` in `actions` to another reviewer while
  the request is pending.
- Front end:
  - `/review` page: the queue and a decision panel (Approve or Reject, a comment
    with a character count, an error summary, and announced confirmations);
  - "Review this change" button on a pending request's page;
  - app bar links to "Change requests" and, for reviewers, "Review queue".
- A second reviewer, **Charlie W** (`charlie.w@standardchangeregister.com`), and
  a pending request raised by Bob (CR-0013) that only Charlie can review.
- `DEMO_REVIEWER2_PASSWORD` (development default `Reviewer-demo-2`; **required
  in production**, so set it on Render before deploying). CI passes a random
  value to its test container.
- Phase 4 UI screenshots, and a Phase 4 flow in `e2e/capture-screenshots.mjs`.

#### Changed

- **Reviewers can raise, edit, submit and implement their own change requests**
  (D32). Admins still cannot.
- Charlie W made one of the seeded review decisions (CR-0006).
- The request summary is one shared component, used on the request page and in
  the decision panel.

### Phase 3: change requests

See [milestone 3](milestones/03-change-requests.md).

#### Added

- Change request API (US2–US4):
  - `GET /api/change-requests`: paged, newest first; engineers see only their own requests;
  - `POST /api/change-requests`: saves a draft with the next CR reference;
  - `GET /api/change-requests/<id>`: includes the reviews and the actions the user may take;
  - `PATCH /api/change-requests/<id>`: edits a draft or rejected request;
  - `POST /api/change-requests/<id>/submit`: submits and classifies the request;
  - `POST /api/change-requests/<id>/implement`: marks an approved request as implemented.
- `GET /api/products` and `GET /api/standard-changes`: active items for the form dropdowns.
- Risk classification as an injected strategy (`RiskClassifier`, `StandardChangeMatchClassifier`).
  Requests that match an active catalogue entry are auto-approved; everything
  else goes to review.
- One state machine (`workflow.py`) for every status change; invalid moves return 409.
- Audit entries: `CR_CREATED`, `CR_UPDATED`, `CR_SUBMITTED`, `CR_AUTO_APPROVED`,
  `CR_SENT_FOR_REVIEW` and `CR_IMPLEMENTED`.
- A pagination helper shared by every list.
- Front end:
  - "My change requests" list with status chips and paging;
  - "Raise a change" form with a live message saying whether the change will be auto-approved;
  - change request page with Submit, Edit and Mark as implemented;
  - edit page.

#### Changed

- The seed classifies requests with the real classifier instead of setting
  risk directly (replaces D22).
- `/` now opens the change request list. The Phase 2 welcome page is removed.
- Navigation notices can show errors as well as confirmations.
- UI screenshots at the start and end of each phase, and a retrospective, in
  every milestone file. `e2e/capture-screenshots.mjs` (Playwright, pinned)
  recaptures them.
- Prettier accepts either line ending (`endOfLine: auto`), so Windows checkouts
  with `core.autocrlf` pass the pre-commit hook.

## [0.0.2] - 2026-12-07

Phase 2: data model, seed data and sign-in.
See [milestone 2](milestones/02-models-auth-seed.md).

### Added

- Database models for the six ERD tables (users, products, standard changes,
  change requests, reviews, audit logs), with CHECK constraints, indexes and
  UTC timestamps.
- Alembic migration `0001`. Its database triggers make the audit log
  insert-only on SQLite and Postgres.
- Seed data, loaded only into an empty database:
  - three demo users: Alice W (engineer), Bob W (security reviewer) and Eve W (admin);
  - 3 products, 7 catalogue entries and 12 change requests in every stored status;
  - reviews and an audit trail for those requests.
- Sign-in (US1):
  - `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` and `GET /api/auth/csrf`;
  - scrypt password hashing;
  - 30-minute rolling sessions in an HttpOnly, SameSite=Lax cookie;
  - CSRF protection on every state-changing request;
  - accounts lock for 15 minutes after 5 failed attempts.
- Role-based access: `role_required` returns 401 when signed out and 403 for the wrong role.
- Audit entries for sign-in, sign-out, failed sign-in and account lockout.
- Domain error types, mapped to HTTP status codes in one place. Validation
  errors give a plain-English message for each field.
- Front end:
  - sign in page with an error summary and accessible field errors;
  - route guard that redirects to sign-in, including after a session timeout;
  - app bar with role, initials and Sign out;
  - sign-in and sign-out confirmations.
- `DEMO_ENGINEER_PASSWORD`, `DEMO_REVIEWER_PASSWORD` and `DEMO_ADMIN_PASSWORD`
  environment variables, required in production.
- Documentation: `docs/DATABASE.md`, the auth endpoints in `docs/API.md`, and
  decisions D14–D23.

### Changed

- The container now runs the migrations, then the seed, then Gunicorn.
- CI's container check passes random demo passwords so the production-mode
  seed can run.
- Each app instance owns its own database connection, replacing a global one.
- Migrations are now checked by black and flake8.

### Removed

- The unused `email-validator` dependency.
- The Phase 1 "hello world" health page. `/` now needs sign-in.

## [0.0.1] - 2026-12-07

Phase 1: repository scaffold, CI/CD and a "hello world" app deployed to Render.
See [milestone 1](milestones/01-repo-scaffold-ci-skeleton-hello-world.md).

### Added

- Flask app factory with:
  - configuration per environment;
  - logging that includes request and user IDs;
  - a JSON error envelope;
  - security headers;
  - serving of the built SPA.
- `GET /api/health`: reports the status of the app and database, and the commit SHA.
- React 19, TypeScript and MUI front end: a hello world page and a "Page not found" page.
- A multi-stage `Dockerfile` and `docker-compose.yml`.
- GitHub Actions:
  - CI: back end, front end, a container check and a Trivy image scan;
  - CD: pushes the image to GHCR, deploys to Render and runs a smoke test.
- Pre-commit hooks for black, flake8, ESLint, Prettier and `tsc`.

[Unreleased]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.2...HEAD
[0.0.2]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.1...0.0.2
[0.0.1]: https://github.com/southsails7/Standard-Change-Register/releases/tag/0.0.1
