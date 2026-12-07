# Milestone 7: End-to-end and accessibility tests, coverage and documentation

**Date:** 2026-12-07
**Branch:** `feat/e2e` (branched from `feat/polish`, which holds Phase 6)
**Status:** Built and verified locally; awaiting review, commit and merge.
No new secrets or environment variables.
**Live app:** <https://standard-change-register-latest.onrender.com/login>

## What was built

- **Playwright suite in CI (D45, D46)**, run against the production-mode
  container, 29 tests:
  - **workflows (10):** sign in, sign out and roles; a matching change is
    auto-approved; a reviewer is blocked from rejecting without a comment, then
    rejects with one, and the engineer sees it; no self-review; a deactivated
    catalogue entry leaves the form; a status card and search filter the list,
    with the filters in the URL; the audit trail and the CSV download;
  - **accessibility (16):** axe with WCAG 2.0–2.2 A and AA on every route, as
    each role, in light and dark mode, at 1280 px and 320 px, plus error and
    dialog states. Any violation, or sideways scrolling at 320 px, fails CI;
  - **keyboard (3):** raising a change from sign-in to confirmation without
    the mouse; the skip link; the 320 px menu opening and closing with focus
    returned.
- **Coverage gates:** the back end was already ≥ 80% (now 99.5% lines); the
  front end now has the same gate on lines, branches, functions and statements
  (`npm run test:coverage`; 96.3% lines, 90.0% branches).
- **Coverage in the README (D47):** badges at the top and a "Test coverage"
  table built from the real reports by `scripts/coverage_summary.py`. CI
  publishes the same table on every run's summary page, and uploads
  `backend-coverage`, `frontend-coverage` and `playwright-report`.
- **Live URL** at the top of the README, plus a Live demo section. The URL is
  also updated in `docs/CI_CD.md` and the accessibility statement.
- **`docs/TEST_PLAN.md`:** the test levels and gates, and every test file
  mapped to the user story it proves (US1–US10).
- **Gaps found and closed:**
  - US10's front-end error boundary was missing; now added and tested (D48);
  - there was no test for "never log passwords or session tokens"; one now
    checks every log record at DEBUG level.
- **Decisions:** D45–D48 in [`docs/DECISIONS.md`](../docs/DECISIONS.md).

## Verification (run locally on 2026-12-07)

| Check | Result |
|---|---|
| `black --check .`, `flake8` | Pass |
| `pytest --cov --cov-fail-under=80` | 414 passed; 99.5% lines, 96.6% branches |
| `npm run lint`, `npm run format:check`, `npx tsc --noEmit` | Pass |
| `npm run test:coverage` | 146 passed; 96.3% lines, 90.0% branches, 95.3% functions |
| `npm run build` | Pass |
| `npx playwright test` against the image in **production mode with random passwords** (as CI runs it) | 29 passed; no passwords or tokens in the container logs |
| The same suite run again on the same container | 29 passed (the tests are repeatable) |

The CI workflow itself runs for the first time when this branch is pushed.

## UI at the start and end of the phase

### Start

The end state of Phase 6.

![Engineer dashboard with the navigation drawer](screenshots/phase-6/03-engineer-dashboard-with-drawer.png)
*Phase 6 dashboard with the navigation drawer*

![Engineer dashboard in dark mode](screenshots/phase-6/04-engineer-dashboard-dark.png)
*Phase 6 dark mode*

### End

Phase 7 changed little that users see (the error page and the statement's
URL). Its output is the test evidence, so these screenshots are the reports.

![Playwright report: 29 passed](screenshots/phase-7/01-playwright-report.png)
*Playwright report: the accessibility, keyboard and workflow suites, 29 passed*

![Back-end coverage report](screenshots/phase-7/02-backend-coverage-report.png)
*Back-end coverage report (pytest-cov)*

![Front-end coverage report](screenshots/phase-7/03-frontend-coverage-report.png)
*Front-end coverage report (Vitest, v8)*

![Accessibility statement with the live URL](screenshots/phase-7/04-accessibility-statement-live-url.png)
*The accessibility statement now names the live URL*

## Retrospective

**What went well**
- Rehearsing CI locally (production mode, random passwords, `CI=1`) before
  pushing caught nothing new. That was the point: the first CI run should not
  be the first time the suite meets a secure-cookie container.
- Running the suite twice on the same container exposed a real bug in a test's
  clean-up (it checked for a button before the table had loaded). Fixing it
  made the suite repeatable.
- Writing the test plan against the actual test files found two gaps, the
  missing error boundary and the untested "no secrets in logs" rule, and one
  wrong claim (lockout is 429, not 423). Each was fixed rather than written
  around.

**What I'd change**
- Branch protection names checks by job name, which nearly made a cosmetic job
  rename block every pull request. Check names should be treated as part of
  the interface from Phase 1.
- The README coverage numbers are a snapshot. A hosted service such as
  Codecov would keep them live, at the cost of a third-party app and a token.
- End-to-end tests share one database and run one at a time (about 2.5
  minutes). A per-test reset would allow parallel runs, but it would need a
  reset route that must never exist in production.

## Next

All seven phases are built. What's left is merging `feat/polish` and
`feat/e2e`, tagging the releases, and the report.
