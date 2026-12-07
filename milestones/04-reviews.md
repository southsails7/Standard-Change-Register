# Milestone 4: Review queue and decisions

**Date:** 2026-12-07
**Branch:** `feat/reviews`
**Status:** Built and verified locally; awaiting review, commit and merge.
**Before deploying, set `DEMO_REVIEWER2_PASSWORD` on Render** (see
[`docs/CI_CD.md`](../docs/CI_CD.md)). Without it the seed fails on start-up.

## What was built

- **Agreed change (D32):** reviewers can raise, edit, submit and implement
  their own requests; admins cannot. A second reviewer, **Charlie W**, was added
  with a pending request raised by Bob (CR-0013), so "a reviewer cannot review
  their own request" (US6, rule 5) can now actually happen and be demonstrated.
- **`ReviewService`** (`app/services/review_service.py`):
  - **the queue (US5):** pending requests oldest first, with days waiting,
    each marked `can_review` (false for your own);
  - **decisions (US6):** approve, or reject with a comment, writing a `reviews` row and
    `CR_APPROVED` / `CR_REJECTED` in one transaction;
  - **rule 5:** reviewing your own request is refused with 403, and
    `REVIEW_BLOCKED` is committed first, so the attempt is recorded;
  - **rule 7:** `move_if_status` makes the status check part of the
    `UPDATE`, so two reviewers deciding at once cannot both succeed (D33).
- **`ReviewCreate` schema:** a comment is required to reject and optional to
  approve. When given it must be 10–1000 characters; blank counts as none.
- **API:** `GET /api/reviews/queue` and `POST /api/change-requests/<id>/reviews`
  (reviewers only). The request detail now offers `review` in `actions` to
  another reviewer. See [`docs/API.md`](../docs/API.md).
- **Front end:**
  - the `/review` page, with the queue and a decision panel (radio group,
    comment with a character count, error summary, confirmation);
  - a "Review this change" button on a pending request's page;
  - simple app bar navigation links (Phase 6 replaces them with the drawer);
  - a Raise a change button for reviewers.
- **Decisions:** D32–D35 in [`docs/DECISIONS.md`](../docs/DECISIONS.md).

## Verification (run locally on 2026-12-07)

| Check | Result |
|---|---|
| `black --check .`, `flake8` | Pass |
| `pytest --cov --cov-fail-under=80` | 331 passed, 99% coverage (`review_service.py`, `reviews.py` schema and routes: 100%) |
| `npm run lint`, `npm run format:check`, `npx tsc --noEmit` | Pass |
| `npm test` | 76 passed |
| `npm run build` | Pass |
| Docker build and run, then the API with curl | Seed: 4 users, 13 requests. Queue lists CR-0009, CR-0013, CR-0010, CR-0011 (4, 3, 2, 1 days); engineer gets 403; Bob on his own CR-0013 gets 403 and a `REVIEW_BLOCKED` audit row; reject without a comment gets 422; **Bob and Charlie deciding CR-0010 at the same moment: one 201, one 409**; Charlie approves CR-0013 (201); Bob raises CR-0014 (201). No passwords or tokens in the logs. |

## UI at the start and end of the phase

Captured with `e2e/capture-screenshots.mjs` (Playwright driving Chrome)
against a Docker build of the phase's code with the seeded demo data.

### Start

The end state of Phase 3: reviewers could only browse all change requests,
with no queue, no way to decide, and no Raise button.

![Bob (reviewer) sees all change requests with a Raised by column and no Raise button](screenshots/phase-3/09-reviewer-all-change-requests.png)
*Bob (reviewer) sees all change requests with a Raised by column and no Raise button*

![A rejected request showing the reviewer's comment and the Edit action](screenshots/phase-3/06-rejected-request-with-review.png)
*A rejected request showing the reviewer's comment (decisions existed only in the seed data)*

### End

![Review queue: pending requests oldest first, with days waiting; Bob's own request is marked "Raised by you"](screenshots/phase-4/01-review-queue.png)
*Review queue: pending requests oldest first, with days waiting; Bob's own request is marked "Raised by you" (US5)*

![Bob opens his own request: no decision form, and an explanation](screenshots/phase-4/02-own-request-cannot-be-reviewed.png)
*Bob opens his own request: no decision form, and an explanation (rule 5)*

![Rejecting without a comment: error summary and inline message](screenshots/phase-4/03-reject-needs-a-comment.png)
*Rejecting without a comment: error summary and inline message (rule 6)*

![After rejecting: the panel closes and a confirmation is announced](screenshots/phase-4/04-rejected-with-confirmation.png)
*After rejecting: the panel closes, the queue updates and a confirmation is announced (US10)*

![Reviewers can now raise a change](screenshots/phase-4/05-reviewer-can-raise-a-change.png)
*Reviewers can now raise a change (D32)*

![Charlie, the second reviewer, can decide Bob's request](screenshots/phase-4/06-second-reviewer-decides-bobs-request.png)
*Charlie, the second reviewer, can decide Bob's request*

![The approved request shows Charlie's decision and comment](screenshots/phase-4/07-approved-request-with-review.png)
*The approved request shows Charlie's decision*

![Review queue and decision panel at 320 px wide](screenshots/phase-4/08-review-queue-320px.png)
*Review queue and decision panel at 320 px wide (WCAG 1.4.10)*

## Retrospective

**What went well**
- The question raised in Phase 2 (US6 could never happen) was settled before
  any review code was written, so the rule, its seed data and its tests were
  designed together instead of being bolted on.
- Concurrency was tested for real: one integration test uses two database
  sessions, and the Docker smoke test fired two decisions at once. Exactly one
  succeeded each time.
- Phase 3's choices paid off. The workflow table already allowed
  `pending_review → approved | rejected`, the server-computed `actions` needed
  one new value (`review`), and the request summary became a shared component
  with no change in behaviour.

**What I'd change**
- Adding a seed user is a config change as well as a data change. The new
  `DEMO_REVIEWER2_PASSWORD` had to go into `config.py`, `ci.yml`, the README,
  `docs/CI_CD.md` and Render together; I'd keep a checklist for that, after
  Phase 2's CI failure for the same reason.
- Adding one seeded request (CR-0013) shifted references and counts in several
  Phase 3 tests. Tests should look requests up by status or title rather than
  assume the seed's numbering.
- The navigation links are a stopgap until Phase 6. Building the drawer
  earlier would have avoided writing them twice.

## Next

Phase 5: admin management of products and the catalogue, the audit log view,
dashboard counts, and search and filters on the change request list.
