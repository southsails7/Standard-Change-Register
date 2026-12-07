# Milestone 3: Change requests (create, edit, submit, classify, implement)

**Date:** 2026-12-07
**Branch:** `feat/change-requests`
**Status:** Built and verified locally; awaiting review, commit and merge.
No new environment variables or Render changes are needed.

## What was built

- **Risk classification (US3)** (`app/services/risk.py`): a `RiskClassifier`
  protocol and a `StandardChangeMatchClassifier`, injected by the composition
  root (strategy pattern, open/closed). An active catalogue match is low risk
  and auto-approved; "Something else", or an entry deactivated since the draft
  was saved, is high risk and goes to review.
- **Workflow** (`app/services/workflow.py`): one table of allowed transitions
  from the state diagram. Every invalid move returns 409 with a message naming
  the request and its status.
- **`ChangeRequestService`**: create, view, list, edit, submit and implement.
  It enforces the section 6 rules:
  - only the requester may act on a request;
  - only draft or rejected requests can be edited;
  - the planned date must not be in the past (UK date), checked on create, edit and submit;
  - the product and catalogue entry must be active.

  Submit and its classification are one transaction, and every step is audited
  with the request's reference.
- **API:** six change request endpoints plus the active product and catalogue
  lists; see [`docs/API.md`](../docs/API.md). The detail response tells the UI
  which actions the user may take.
- **Shared pagination** (`app/repositories/pagination.py`), used by the list.
- **Seed:** now classifies requests with the real classifier (replaces D22).
- **Front end:**
  - "My change requests" (paged table with accessible status chips);
  - "Raise a change" (react-hook-form + zod, error summary, character counts,
    type-of-change radio group, live auto-approval message, Save draft and Submit);
  - change request page (details, reviews, Submit, Edit, Mark as implemented,
    with announced confirmations);
  - edit page.
- **Decisions:** D24–D31 in [`docs/DECISIONS.md`](../docs/DECISIONS.md).

## Verification (run locally on 2026-12-07)

| Check | Result |
|---|---|
| `black --check .`, `flake8` | Pass |
| `pytest --cov --cov-fail-under=80` | 288 passed, 99% coverage |
| `npm run lint`, `npm run format:check`, `npx tsc --noEmit` | Pass |
| `npm test` | 61 passed |
| `npm run build` | Pass |
| `docker compose up --build`, then the API flow with curl | Draft CR-0013 → submit → auto-approved (low) → implemented; "Something else" CR-0014 → pending review (high); past date → 422; reviewer PATCH → 403; audit rows logged for each step |

## UI at the start and end of the phase

Captured with `e2e/capture-screenshots.mjs` (Playwright driving Chrome) against a Docker build of the phase's code with the seeded demo data.

### Start

The end state of Phase 2 (tag `0.0.2`): sign in and an empty signed-in home page.

![Sign in page](screenshots/phase-2/01-sign-in.png)
*Sign in page*


![Signed in: confirmation toast, role chip, initials and Sign out (US10)](screenshots/phase-2/04-signed-in-home.png)
*Signed in: confirmation toast, role chip, initials and Sign out (US10)*


### End

![My change requests: paged table with text-labelled status chips (US4)](screenshots/phase-3/01-my-change-requests.png)
*My change requests: paged table with text-labelled status chips (US4)*


![Raise a change: error summary when required fields are missing](screenshots/phase-3/02-raise-a-change-error-summary.png)
*Raise a change: error summary when required fields are missing*


![Live message: a catalogue match will be auto-approved (US3)](screenshots/phase-3/03-raise-a-change-will-be-auto-approved.png)
*Live message: a catalogue match will be auto-approved (US3)*


![Live message: "Something else" goes to a security reviewer](screenshots/phase-3/04-raise-a-change-will-be-reviewed.png)
*Live message: "Something else" goes to a security reviewer*


![After Submit: CR-0013 auto-approved, with Mark as implemented offered](screenshots/phase-3/05-submitted-and-auto-approved.png)
*After Submit: CR-0013 auto-approved, with Mark as implemented offered*


![A rejected request showing the reviewer's comment and the Edit action](screenshots/phase-3/06-rejected-request-with-review.png)
*A rejected request showing the reviewer's comment and the Edit action*


![Editing a rejected request, which returns it to draft (D26)](screenshots/phase-3/07-edit-rejected-request.png)
*Editing a rejected request, which returns it to draft (D26)*


![My change requests at 320 px wide](screenshots/phase-3/08-my-change-requests-320px.png)
*My change requests at 320 px wide*


![Bob (reviewer) sees all change requests with a Raised by column and no Raise button](screenshots/phase-3/09-reviewer-all-change-requests.png)
*Bob (reviewer) sees all change requests with a Raised by column and no Raise button*

## Retrospective

**What went well**
- The risk rule lives in one injected strategy. The seed now uses the same
  classifier, which removed a duplicated copy of the rule (D22) and means
  demo data can never disagree with the real behaviour.
- The server sends the allowed `actions` with each request, so the buttons in
  the UI come from the same workflow table that enforces the 409s.
- A Docker smoke test of the whole flow, plus these screenshots, checked the
  built image rather than only the test doubles.

**What I'd change**
- Raise design gaps before building rather than recording them afterwards.
  D26 (rejected → draft on edit), D27, D28 (403 for other engineers' requests)
  and D31 (the extra edit route) were reasonable but were decided without
  asking.
- Run the full lint (including the React Compiler rules) while writing
  components, not at the end; switching `watch` to `useWatch` and splitting
  modules for react-refresh cost a rework pass.
- Capture screenshots and write the milestone as the phase goes, not after it.
  The capture script now makes that a single command.

## Still open

- **US6 / rule 5** (a reviewer reviewing their own request) still cannot arise
  with one role per user. To be decided before Phase 4 is built.

## Next

Phase 4: review queue (oldest first) and approve/reject decisions, with the
state check inside the transaction so two reviewers cannot both decide.
