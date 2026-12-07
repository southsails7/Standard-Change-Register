# Changelog

All notable changes to the Standard Change Register are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Until 1.0.0 the API and database schema may change between minor versions.
Each phase's details are in [`milestones/`](milestones/), and the reasons for
each design choice are in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## [Unreleased]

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

[Unreleased]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.1...HEAD
[0.0.1]: https://github.com/southsails7/Standard-Change-Register/releases/tag/0.0.1
