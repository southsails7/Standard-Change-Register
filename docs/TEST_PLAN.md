# Test plan

How the Standard Change Register is tested, and which tests prove each user
story (US1–US10) in `BUILD_PROMPT.md` section 2. The current results and
coverage are in the README's [Test coverage](../README.md#test-coverage)
section and on every CI run's summary page.

## Test levels and quality gates

| Level | Tool | Where | Runs against | CI gate |
|---|---|---|---|---|
| Unit | pytest | `backend/tests/unit/` (247 tests) | Services, access policy, schemas, classifier and workflow, with in-memory fake repositories (no database, no Flask) | Must pass; combined back-end coverage ≥ 80% |
| Integration | pytest + Flask test client | `backend/tests/integration/` (186 tests) | Every endpoint through the real stack and a temporary SQLite database, including the audit triggers | Must pass; included in the coverage gate |
| Front-end component | Vitest + React Testing Library | `frontend/tests/` (158 tests) | Pages, shared components, forms, route guards and theme, with the API mocked at `fetch` | Must pass; lines, branches, functions and statements ≥ 80% |
| End to end | Playwright | `e2e/tests/workflows.spec.mjs` (10 tests) | The built Docker image in production mode, in Chromium | Must pass |
| Accessibility | Playwright + axe-core | `e2e/tests/accessibility.spec.mjs` (16 tests) | Every route, as each role, in light and dark mode, at 1280 px and 320 px, plus error and dialog states; tags `wcag2a`–`wcag22aa` | Any violation, or the page scrolling sideways at 320 px, fails CI |
| Keyboard | Playwright | `e2e/tests/keyboard.spec.mjs` (3 tests) | Raising a change with the keyboard only; the skip link; the 320 px menu | Must pass |

Linting (black, flake8, ESLint, Prettier, `tsc`) runs in CI and in the
pre-commit hooks, and the Docker image is scanned by Trivy (fails on CRITICAL).

## Tests by user story

Test files are relative to `backend/tests/`, `frontend/tests/` or `e2e/tests/`.

| Test | Story | Expected result |
|---|---|---|
| `unit/test_auth_service.py` | US1 | Correct password signs in; wrong email or password gives one generic message; 5 failures lock the account for 15 minutes; passwords are only ever compared as Werkzeug hashes |
| `integration/test_auth_api.py` | US1 | Login sets a session; wrong details give 401 with the generic message; lockout gives 429; logout ends the session; `LOGIN_SUCCESS`, `LOGIN_FAILED`, `ACCOUNT_LOCKED` and `LOGOUT` are audited; the session expires after 30 minutes idle |
| `integration/test_role_required.py`, `AppRoutes.test.tsx` | US1 | 401 when signed out (the UI redirects to sign in); 403 and a "no permission" page for the wrong role |
| `LoginPage.test.tsx` | US1 | Error summary with links for missing fields; server message shown; paste allowed in the password field; no CAPTCHA |
| `workflows.spec.mjs` › US1 | US1 | In the browser: wrong details are refused; sign in reaches the dashboard; sign out really ends the session; an engineer cannot open admin pages |
| `unit/test_change_request_service.py`, `unit/test_validation.py` | US2 | Required fields and lengths enforced; planned date not before today in London; drafts get CR-0001-style references; `CR_CREATED` audited |
| `integration/test_change_requests_api.py` | US2 | 201 with the draft; 422 with field messages; engineers get 403 for other engineers' requests; only drafts and rejected requests can be edited |
| `RaiseChangePage.test.tsx`, `ChangeRequestPage.test.tsx` | US2 | Error summary links to each field; character counts; server errors shown on the right field; Save draft and Submit both confirm |
| `RaiseChangePage.test.tsx` › unsaved work, `ChangeRequestPage.test.tsx`, `drafts.test.ts`, `AppRoutes.test.tsx` | US2 | Values typed before a session timeout come back after signing in again and can be discarded; another user's or an out-of-date edit draft is ignored; saving or signing out deletes it; blocked storage is ignored (D51) |
| `unit/test_risk_classifier.py`, `unit/test_workflow.py` | US3 | An active catalogue entry gives `low` and `auto_approved`; none or inactive gives `high` and `pending_review`; only allowed status transitions succeed |
| `workflows.spec.mjs` › US2, US3; `keyboard.spec.mjs` | US2, US3 | In the browser, by mouse and by keyboard only: a change matching SC-004 is auto-approved and the confirmation names the entry |
| `integration/test_filters_and_dashboard_api.py` › counts | US4 | Engineers count only their own requests; reviewers and admins count all |
| `MyRequestsPage.test.tsx`, `DashboardFilters.test.tsx`, `statuses.test.tsx` | US4 | Paged list, newest first; four status cards link to filtered lists; every chip has a text label and meets contrast in light and dark mode |
| `unit/test_review_service.py` › queue, `integration/test_reviews_api.py` › queue | US5 | Only `pending_review`, oldest first, with days waiting in UK dates; your own requests marked `can_review: false`; reviewers only (403 otherwise) |
| `unit/test_access.py` | US4, US6 | Engineers are scoped to their own requests; only the owner may change a request; the actions offered follow the workflow; a reviewer is never offered their own request to review |
| `unit/test_review_service.py` › decisions, `integration/test_reviews_api.py` | US6 | Rejecting needs a 10–1000 character comment (422); reviewing your own request is 403 and writes `REVIEW_BLOCKED`; only pending requests can be decided (409); two simultaneous decisions: one wins, one gets 409 |
| `ReviewQueuePage.test.tsx` | US6 | Decision panel requires a choice and a comment to reject; explains why your own request cannot be reviewed; shows the server's 409 message |
| `workflows.spec.mjs` › US5, US6 | US5, US6 | In the browser: a reviewer is blocked from rejecting without a comment, rejects with one, and the engineer sees the comment; a reviewer cannot review their own request |
| `unit/test_catalogue_service.py`, `integration/test_admin_api.py`, `integration/test_catalogue_api.py` | US7 | Admins only; duplicate product names 409 (any case); codes generated by the server; deactivate and reactivate audited; no DELETE (405); inactive items vanish from dropdowns and matching |
| `integration/test_duplicates.py`, `unit/test_change_request_service.py` › numbering, `unit/test_catalogue_service.py` › clashes | US2, US7 | Two requests saving at the same moment: the second takes the next CR or SC number instead of failing; after three clashes, 409 not 500; product names that differ only in case are refused by the database too (migration `0002`) |
| `AdminPages.test.tsx` | US7 | Add, edit, deactivate and reactivate with confirmations; form errors before sending; the server's duplicate message |
| `workflows.spec.mjs` › US7 | US7 | In the browser: an admin deactivates SC-002 and it disappears from the engineer's form |
| `integration/test_filters_and_dashboard_api.py` › filters | US8 | Search on reference and title ignoring case; `%` and `_` matched literally; status, product and date range combine with AND; engineers only ever search their own; invalid filters 422 |
| `DashboardFilters.test.tsx`, `workflows.spec.mjs` › US4, US8 | US8 | Filters are kept in the URL and survive reloads; out-of-order dates are caught before searching |
| `unit/test_audit_service.py`, `unit/test_audit_log_service.py`, `integration/test_audit_api.py` | US9 | Admins only; newest first, paged, filtered by text, action and UK date range; CSV export with formula cells neutralised, itself audited; no update or delete routes (405) |
| `integration/test_database.py` | US9 | The SQLite triggers make `UPDATE` and `DELETE` on `audit_logs` raise "audit_logs is insert-only" |
| `AuditLogPage.test.tsx`, `workflows.spec.mjs` › US9 | US9 | The audit table shows who, what, which request and details; Download CSV uses the same filters and downloads `audit-log-YYYY-MM-DD.csv` |
| `unit/test_errors.py`, `integration/test_app_shell.py` | US10 | Every API error is a JSON envelope with a plain message; unexpected errors give a safe 500 with no internals; unknown API paths give a JSON 404; unknown pages get the SPA |
| `ErrorBoundary.test.tsx`, `AppRoutes.test.tsx` (404) | US10 | A rendering error shows "Sorry, there is a problem with the service" instead of a blank page; unknown routes show "Page not found" |
| Confirmation checks in the page tests and `workflows.spec.mjs` | US10 | Every successful action shows an announced confirmation; every failure shows a plain-English message |
| `accessibility.spec.mjs`, `keyboard.spec.mjs`, `theme.test.ts`, `Layout.test.tsx` | All (WCAG 2.2 AA) | No axe violations on any route, role, colour mode or width; no sideways scrolling at 320 px; all text 4.5:1 and controls 3:1 in both modes; everything works by keyboard; skip link; the dark mode toggle announces its state |

Supporting tests that are not tied to one story include `test_frontend_contract.py`
(the front end's copies of roles, statuses, actions, audit actions and field
length limits match the back end), `test_config.py`
(production refuses insecure defaults), `test_logging_config.py` (request IDs and log
rotation), `test_no_secrets_in_logs.py` (no password, CSRF token or session
cookie appears in any log record, at DEBUG level), `test_seed*.py` (seed data and its audit trail),
`test_health*.py`, `client.test.ts` (CSRF handling) and `sharedComponents.test.tsx` (the shared table, page header, loading and error states, and number helpers).

## Running the tests

See the README's [Tests and quality checks](../README.md#tests-and-quality-checks)
for the commands. The end-to-end suites need a running container:

```bash
docker build -t scr:local .
docker run --rm -d -p 8000:10000 -e FLASK_ENV=development scr:local
cd e2e && npm ci && PW_CHANNEL=chrome npx playwright test
```

The tests create their own data with unique titles and put back anything
they change (the admin test reactivates SC-002), so they can be run again
against the same container.
