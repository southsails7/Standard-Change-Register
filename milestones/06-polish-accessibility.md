# Milestone 6: Front-end polish, dark mode and accessibility

**Date:** 2026-12-07
**Branch:** `feat/polish`
**Status:** Built and verified locally; awaiting review, commit and merge.
Front end only: no API, schema or environment changes.

## What was built

- **Dark mode (requested this phase, D41):**
  - a "Dark mode" toggle button (`aria-pressed`) in the app bar of every page;
  - it follows the device setting until you choose, then remembers your choice on that device;
  - both palettes are verified for WCAG 2.2 AA contrast in tests, including dark versions of all seven status colours;
  - native date pickers switch too.
- **Navigation drawer (wireframes 2–5, D42):**
  - role-based items, with the current page marked by `aria-current`, bold text and a bar;
  - below 900 px it collapses behind a "Menu" button into a focus-trapped modal drawer.
- **Accessibility statement (D43):**
  - at `/accessibility`, open to everyone and linked from the footer of every page;
  - follows the GOV.UK sample structure and is complete, not a draft;
  - records exactly what was tested and what hasn't been yet (screen readers, speech recognition, an independent audit).
- **Favicon:** a blue shield (security assurance) with a white tick (approved),
  in the theme's primary colour.
- **Accessibility pass (D44):** `e2e/axe-audit.mjs` runs axe-core
  (`wcag2a`–`wcag22aa`) and a 320 px reflow check on 92 page states: every
  page, as each role, light and dark, desktop and 320 px, plus error and dialog
  states. Fixes:
  - error summary links made at least 24 px tall (2.5.8);
  - input borders made solid grey to pass 3:1 (1.4.11);
  - toasts moved to the bottom so they don't cover the app bar (2.4.11);
  - a visible focus ring everywhere (white on the blue app bar);
  - 44 px app bar buttons;
  - the footer link fixed at the bottom left of every page, including sign-in.

## Verification (run locally on 2026-12-07)

| Check | Result |
|---|---|
| `npm run lint`, `npm run format:check`, `npx tsc --noEmit` | Pass |
| `npm test` | 144 passed (48 new, covering the drawer, dark mode, the statement and contrast in both themes) |
| `npm run build` | Pass |
| `black --check .`, `flake8`, `pytest --cov --cov-fail-under=80` | Pass (back end unchanged: 413 passed, 99%) |
| `node e2e/axe-audit.mjs` against the Docker build | **92 page states checked, 0 problems** (it found 11 problems before the fixes) |
| `GET /favicon.svg` from the container | 200 `image/svg+xml` |

## UI at the start and end of the phase

Captured with `e2e/capture-screenshots.mjs` (Playwright driving Chrome)
against a Docker build of the phase's code with the seeded demo data.

### Start

The end state of Phase 5: links in the app bar, light mode only, and no
accessibility statement.

![Dashboard with app bar links](screenshots/phase-5/01-dashboard-cards-and-filters.png)
*Phase 5 dashboard: navigation links in the app bar, and the toast covering them*

![Admin audit log at the end of Phase 5](screenshots/phase-5/12-audit-log.png)
*Phase 5 audit log*

### End

![Sign in, light mode, with the statement link at the bottom left](screenshots/phase-6/01-sign-in-light.png)
*Sign in: the Dark mode button, and the footer link at the bottom left*

![Sign in, dark mode](screenshots/phase-6/02-sign-in-dark.png)
*Sign in in dark mode*

![Engineer dashboard with the navigation drawer](screenshots/phase-6/03-engineer-dashboard-with-drawer.png)
*The navigation drawer from the wireframe; the current page is marked by more than colour*

![Engineer dashboard in dark mode](screenshots/phase-6/04-engineer-dashboard-dark.png)
*Dark mode: every status chip and card meets AA contrast*

![Raise a change errors in dark mode](screenshots/phase-6/05-raise-a-change-errors-dark.png)
*Error summary and inline errors in dark mode*

![Navigation menu open at 320 px](screenshots/phase-6/06-navigation-menu-320px.png)
*At 320 px the drawer opens from the Menu button (full-page capture, so the overlay ends at the first screen)*

![Reviewer queue with the drawer](screenshots/phase-6/07-reviewer-queue-with-drawer.png)
*Bob's drawer starts with the Review queue*

![Reviewer queue in dark mode](screenshots/phase-6/08-reviewer-queue-dark.png)
*Review queue and decision panel in dark mode*

![Admin audit log in dark mode](screenshots/phase-6/09-admin-audit-log-dark.png)
*Admin audit log in dark mode*

![Admin products in dark mode](screenshots/phase-6/10-admin-products-dark.png)
*Admin products in dark mode*

![Accessibility statement](screenshots/phase-6/11-accessibility-statement.png)
*The accessibility statement (GOV.UK structure)*

![Skip link focused](screenshots/phase-6/12-skip-link-focused.png)
*Pressing Tab first shows the skip link with its focus ring*

## Retrospective

**What went well**
- Keeping every colour in one `PALETTES` table made dark mode a data change,
  and the same table drives the contrast tests, so a colour that fails AA
  cannot be merged.
- Running axe across roles, modes, widths and error states found real issues
  that the unit tests could not see (target size, and colours mid-transition),
  and gave a measurable result for the statement: 92 states, 0 problems.
- The statement records only what was actually tested, so it can be defended
  as it stands.

**What I'd change**
- MUI's default input border fails 1.4.11. It was missed in Phases 1–5 because
  the contrast table only covered text; non-text colours should have been in
  the table from Phase 1.
- jsdom applies media queries at a fixed width, so the mobile menu test has to
  query hidden elements. The real-browser audit covers it, but Phase 7's
  Playwright tests should test the menu properly at 320 px.
- The audit is a script, not yet a CI gate. It should run on every PR (Phase 7).

## Next

Phase 7: Playwright end-to-end tests and the axe suite in CI (failing on any
violation), a keyboard-only test of raising a change, coverage gates, and the
final documentation.
