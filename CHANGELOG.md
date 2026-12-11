# Changelog

All notable changes to the Standard Change Register are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
From 1.0.0, a change that breaks the API or database schema needs a new
major version.
Each phase's details are in [`milestones/`](milestones/), and the reasons for
each design choice are in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## [1.0.0] - 2026-12-11

### Added

- Unsaved work on the raise and edit forms is kept in the browser tab. If the
  session times out, signing in again brings the form back as it was, with a
  "Discard unsaved changes" button. Saving or signing out deletes it (D51).
- `backend/tests/unit/test_frontend_contract.py` also fails if the front
  end's field length limits drift from the back end's.

### Changed

- **Refactor, no change in behaviour** (D52): field length limits live in
  `api/limits.ts`; error summaries and 422 handling share
  `components/fieldErrors.ts`; both filter bars share `useFilterDraft` and
  `FilterPanel`; `useNotify` replaces five copies of navigate-with-a-notice;
  `ManagedList` is typed by its input instead of casting.
- "Clear filters" on the audit log appears only once a filter is set, as on
  the change request list.

## [0.0.9] - 2026-12-11

### Added

- `backend/tests/unit/test_frontend_contract.py` fails if the front end's
  roles, statuses, risk levels, decisions, actions or audit action list
  drift from the back-end enums.

### Changed

- **Refactor, no change in behaviour:**
  - back end: one `highest_number` query for CR and SC numbering; one
    `VALIDATION_MESSAGE`; `PageResponse.from_page` takes any converter, so
    the review queue no longer builds its page by hand; one generic
    `ItemsResponse[T]` replaces four list schemas; `require_found` and
    `find_change_request` replace copied "not found" checks; unused
    `ChangeRequestService.available_actions` removed;
  - front end: `Page<T>`, `apiGetItems` and `queryString` live in
    `api/client.ts`, replacing two copies of `ListResponse` and three
    query-string builders.

### Fixed

- Two change requests (or catalogue entries) created at the same moment
  could get the same number, and the second failed with a 500. A clash with
  a unique rule is now a 409, and the next number is tried, up to three
  times (D50).
- Two admins could add product names that differ only in case at the same
  moment. Migration `0002` adds a case-insensitive unique index, and a clash
  gets the usual "A product called … already exists." (D50)

## [0.0.8] - 2026-12-07

### Changed

- **Refactor, no change in behaviour** (D49):
  - back end: change requests, statuses and review decisions carry their own
    behaviour; access rules live in one `ChangeRequestPolicy` class; one
    audit helper for change requests; products and catalogue entries share
    an `ActivatableMixin` and are edited through one interface;
  - front end: shared `DataTable`, `PageHeader`, `QueryStatus` and
    `EmptyState` components and number helpers replace markup copied across
    five pages;
  - comments and docstrings trimmed to the reasons the code cannot show.
- New unit tests for the access policy and the shared components.

## [0.0.7] - 2026-12-07

### Phase 7: end-to-end and accessibility tests, coverage and documentation

See [milestone 7](milestones/07-tests-coverage-docs.md).

#### Added

- **Playwright suite** in `e2e/tests`, run by CI against the production-mode
  container (29 tests):
  - `workflows.spec.mjs`: one test per user-story flow, including
    auto-approval, rejection blocked without a comment then accepted, no
    self-review, a deactivated catalogue entry leaving the form, filters in
    the URL, and the audit trail and CSV download;
  - `accessibility.spec.mjs`: axe (WCAG 2.0–2.2 A and AA) on every route,
    as each role, in light and dark mode, at 1280 px and 320 px, including
    error and dialog states. Any violation, or sideways scrolling at 320 px,
    fails CI;
  - `keyboard.spec.mjs`: raising a change with the keyboard only, the skip
    link, and the 320 px menu.
- **Front-end coverage gate**: `npm run test:coverage` fails below 80% for
  lines, branches, functions or statements (currently 96% lines, 90% branches).
- **Coverage in the README**: badges and a table (tests, line, branch and
  function coverage, and the gate for each suite) built from the real reports
  by `scripts/coverage_summary.py`. Every CI run shows the same table on its
  summary page.
  The badges are SVG files in `docs/badges/` (no external image service),
  coloured so their white text meets WCAG AA contrast.
- The **live app URL** at the top of the README, with a Live demo section.
- `docs/TEST_PLAN.md`: test levels, gates, and every test file mapped to the
  user story it proves (US1–US10).
- A front-end **error boundary** (US10): a rendering error shows "Sorry, there
  is a problem with the service" instead of a blank page.
- A test that no password, CSRF token or session cookie appears in any log
  record, even at DEBUG level.
- CI uploads the `frontend-coverage` and `playwright-report` artefacts.

#### Changed

- The live URL is now `https://standard-change-register-latest.onrender.com`
  (README, `docs/CI_CD.md` and the accessibility statement).
- The CI end-to-end job generates its own masked random demo passwords and
  runs the Playwright suite against the container.
- Vitest's per-test timeout is 15 s: form-typing tests take about 4 s with
  coverage instrumentation, so the 5 s default made them flaky.

## [0.0.6] - 2026-12-07

### Phase 6: front-end polish, dark mode and accessibility

See [milestone 6](milestones/06-polish-accessibility.md).

#### Added

- **Dark mode.** A "Dark mode" toggle button in the app bar (`aria-pressed`),
  on every page including sign-in. It follows the device setting until you
  choose, and remembers your choice on this device (`localStorage`). Native
  controls such as date pickers switch too.
- Light and dark themes whose text and control colours are all verified for
  WCAG 2.2 AA contrast in `tests/theme.test.ts`, with dark versions of every
  status colour.
- The **navigation drawer** from the wireframes, showing only the pages each
  role can use. On screens narrower than 900 px it collapses behind a Menu button.
- The **accessibility statement** at `/accessibility`, following the GOV.UK
  sample structure. It is open to everyone and linked from the footer of every page.
- A favicon: a blue shield with a white tick (`frontend/public/favicon.svg`).
- `e2e/axe-audit.mjs` runs axe-core (WCAG 2.0–2.2 A and AA) and a 320 px
  reflow check on every page, as each role, in light and dark mode. It covers
  92 page states, including error and dialog states.
- Phase 6 UI screenshots, and a Phase 6 flow in `e2e/capture-screenshots.mjs`.

#### Changed

- The drawer replaces the app bar links ("Raise a change" and the catalogue are
  now drawer items).
- Input borders are solid grey instead of MUI's faint default, which failed
  1.4.11 Non-text Contrast.
- A focus ring on every focusable element; on the blue app bar it is white.
- Error summary links are at least 24 px tall (2.5.8 Target Size).
- Confirmation toasts appear at the bottom, so they no longer cover the app bar
  (2.4.11 Focus Not Obscured).
- The footer runs the full width of the page, with the statement link at the
  bottom left; the sign-in card's own copy of the link was removed.

## [0.0.5] - 2026-12-07

### Phase 5: admin, audit log and dashboard

See [milestone 5](milestones/05-admin-audit-dashboard.md).

#### Added

- Search and filters on `GET /api/change-requests` (US8): `q` (reference or
  title), `status`, `product_id`, `planned_from` and `planned_to`, combined with
  AND. Wildcards are matched literally, and an out-of-order date range is a 422.
- `GET /api/dashboard/counts` (US4): requests per status, scoped like the list.
- Admin API (US7), admins only:
  - `GET`, `POST /api/admin/products` and `PATCH /api/admin/products/<id>`;
  - `GET`, `POST /api/admin/standard-changes` and `PATCH /api/admin/standard-changes/<id>`;
  - duplicate product names are 409; catalogue codes are generated by the server;
  - deactivate and reactivate with `is_active`. There is no delete.
- Audit log API (US9), admins only: `GET /api/audit` (paged, newest first,
  filters `q`, `action`, `from`, `to`) and `GET /api/audit/export.csv`, which
  neutralises formula cells and is audited.
- Audit actions `PRODUCT_REACTIVATED`, `SC_REACTIVATED` and `AUDIT_EXPORTED`
  (no migration needed).
- Front end:
  - status count cards on `/requests`, each linking to the filtered list;
  - a filter bar, with the filters kept in the URL;
  - read-only `/catalogue` for engineers and reviewers;
  - `/admin/products` and `/admin/catalogue` (table, add/edit dialog,
    deactivate/reactivate);
  - `/admin/audit` (filters, paged table, Download CSV);
  - app bar links for the new pages.
- Phase 5 UI screenshots, and a Phase 5 flow in `e2e/capture-screenshots.mjs`.

#### Changed

- `CatalogueService` now handles admin changes as well as the dropdowns. All
  PATCH schemas share an `UpdateSchema` base class.
- Audit reads go through a new `AuditLogReader`; `AuditRepository` stays insert-only.

## [0.0.4] - 2026-12-07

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

## [0.0.3] - 2026-12-07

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

[1.0.0]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.9...1.0.0
[0.0.9]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.8...0.0.9
[0.0.8]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.7...0.0.8
[0.0.7]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.6...0.0.7
[0.0.6]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.5...0.0.6
[0.0.5]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.4...0.0.5
[0.0.4]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.3...0.0.4
[0.0.3]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.2...0.0.3
[0.0.2]: https://github.com/southsails7/Standard-Change-Register/compare/0.0.1...0.0.2
[0.0.1]: https://github.com/southsails7/Standard-Change-Register/releases/tag/0.0.1
