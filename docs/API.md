# API reference

All endpoints are under `/api`, are served from the same origin as the SPA, and
exchange JSON. Every response includes an `X-Request-ID` header; quote it when
reporting a problem so the matching log lines can be found.

## Conventions

### Sessions and CSRF

- Signing in sets an **HttpOnly, SameSite=Lax** session cookie (also `Secure`
  in production). The session ends after **30 minutes without a request**; each
  request extends it. The server rejects an expired cookie even if a browser
  still sends it.
- Every `POST`, `PATCH`, `PUT` and `DELETE` needs a CSRF token in the
  `X-CSRFToken` header. Get one from `GET /api/auth/csrf`. The token is tied to
  the session, so fetch a new one after signing in or out. A missing or stale
  token returns `400 CSRF_FAILED`; the SPA then fetches a new token and retries
  once.

### Error envelope

Every error uses the same shape. `fields` appears only for validation errors.

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "There is a problem with the information you entered.",
    "fields": { "email": "Enter an email address in the correct format, like name@standardchangeregister.com" }
  }
}
```

| Status | `code` | Meaning |
|---|---|---|
| 400 | `BAD_REQUEST` | Malformed request (for example the body is not a JSON object) |
| 400 | `CSRF_FAILED` | Missing or invalid CSRF token |
| 401 | `UNAUTHENTICATED` | Not signed in, session expired, or wrong email/password |
| 403 | `FORBIDDEN` | Signed in but not allowed (wrong role or not the owner) |
| 404 | `NOT_FOUND` | Resource or `/api` path does not exist |
| 405 | `METHOD_NOT_ALLOWED` | Wrong HTTP method for the path |
| 409 | `CONFLICT` | Not allowed in the current state (for example an invalid workflow transition) |
| 422 | `VALIDATION_ERROR` | Body or query string failed validation; see `fields` |
| 429 | `ACCOUNT_LOCKED` | Too many failed sign-ins; the account is locked for 15 minutes |
| 500 | `INTERNAL_ERROR` | Unexpected error; details are only in the server log |

Validation rules for every field are defined by the Pydantic schemas in
`backend/app/schemas/`. Request bodies reject unknown fields, and strings are
trimmed (except passwords).

---

## Health

### `GET /api/health`

Public. Reports whether the app and its database are working. Used by the
Docker `HEALTHCHECK`, Render and the CD smoke test.

**200 OK**

```json
{ "status": "ok", "database": "ok", "version": "3f9c2e1d..." }
```

**503 Service Unavailable**: the database cannot be reached.

```json
{ "status": "degraded", "database": "unreachable", "version": "3f9c2e1d..." }
```

`version` is the Git commit SHA the image was built from (`dev` locally).

---

## Authentication (US1)

### `GET /api/auth/csrf`

Public. Issues a CSRF token for the current session.

```json
{ "csrf_token": "IjA1YjM5..." }
```

### `POST /api/auth/login`

Public (CSRF token required). Signs in and starts a 30-minute rolling session.

Request:

```http
POST /api/auth/login
Content-Type: application/json
X-CSRFToken: IjA1YjM5...

{ "email": "alice.w@standardchangeregister.com", "password": "Engineer-demo-1" }
```

| Field | Rules |
|---|---|
| `email` | Required, at most 254 characters, `name@domain.tld` format. Trimmed and lower-cased. |
| `password` | Required, 1–128 characters. Not trimmed. |

**200 OK**: the signed-in user.

```json
{ "id": 1, "name": "Alice W", "email": "alice.w@standardchangeregister.com", "role": "engineer" }
```

| Status | When | Example message |
|---|---|---|
| 401 `UNAUTHENTICATED` | Unknown email, wrong password or deactivated account (always the same message) | `Email address or password is incorrect.` |
| 422 `VALIDATION_ERROR` | Missing or badly formatted fields | `fields.email`: `Enter an email address in the correct format, like name@standardchangeregister.com` |
| 429 `ACCOUNT_LOCKED` | The 5th consecutive failure, and any attempt during the 15-minute lock | `This account is locked because of too many failed sign-in attempts. Try again in 15 minutes.` |

Audit: `LOGIN_SUCCESS`; `LOGIN_FAILED` (details give the reason and, for a
wrong password, "attempt n of 5"); `ACCOUNT_LOCKED` when the limit is reached.
A failed sign-in with an unknown email is logged but not audited, because an
audit row must belong to a real user.

### `POST /api/auth/logout`

Any signed-in user (CSRF token required). Ends the session. Audit: `LOGOUT`.

```json
{ "message": "You have signed out." }
```

401 if nobody is signed in.

### `GET /api/auth/me`

Any signed-in user. Returns the current user and role, in the same shape as
the login response. 401 if nobody is signed in or the session has expired.

---

## Products and catalogue (dropdowns)

### `GET /api/products`

Any signed-in user. Active products in name order. A deactivated product
cannot receive new requests, so it is not listed.

```json
{ "items": [ { "id": 1, "name": "Case Portal", "description": "Caseworker web application for managing cases." } ] }
```

### `GET /api/standard-changes`

Any signed-in user. Active catalogue entries in code order. A deactivated
entry can no longer be matched, so it is not listed.

```json
{ "items": [ { "id": 4, "code": "SC-004", "title": "Minor user interface change", "description": "Small front-end change..." } ] }
```

---

## Change requests (US2–US4)

### Change request object

Every change request endpoint returns this shape. List items omit `reviews`
and `actions`.

```json
{
  "id": 13,
  "reference": "CR-0013",
  "title": "Add reset button to the appeal form",
  "description": "Front-end only: adds a Reset form button.",
  "status": "auto_approved",
  "risk_level": "low",
  "planned_date": "2026-12-14",
  "created_at": "2026-12-07T17:01:24Z",
  "updated_at": "2026-12-07T17:01:25Z",
  "product": { "id": 1, "name": "Case Portal" },
  "requester": { "id": 1, "name": "Alice W" },
  "standard_change": { "id": 4, "code": "SC-004", "title": "Minor user interface change" },
  "reviews": [
    { "id": 3, "decision": "rejected", "comment": "Scope it down.", "decided_at": "2026-12-06T10:00:00Z", "reviewer": { "id": 2, "name": "Bob W" } }
  ],
  "actions": ["implement"]
}
```

- `status` is one of: `draft`, `auto_approved`, `pending_review`, `approved`,
  `rejected` or `implemented`. `submitted` is never stored, because classification
  happens in the same transaction as the submit.
- `risk_level` is `null` until the request is submitted.
- `standard_change` is `null` for "Something else".
- `actions` lists what the signed-in user may do next: `edit`, `submit` and/or
  `implement`. The server works this out from the workflow rules, so the UI never
  repeats them. It is empty for anyone but the requester.
- Timestamps are UTC (ISO 8601). `planned_date` is a calendar date, compared
  with today's date in Europe/London.

### `GET /api/change-requests`

Any signed-in user. Newest first. **Engineers see only their own requests;
reviewers and admins see everyone's.**

| Query | Rules |
|---|---|
| `page` | Whole number ≥ 1, default 1 |
| `page_size` | 1–100, default 20 |

```json
{ "items": [ { "...": "change request object" } ], "total": 14, "page": 1, "page_size": 20, "pages": 1 }
```

The `q`, `status`, `product_id`, `planned_from` and `planned_to` filters are
added in Phase 5.

### `POST /api/change-requests`

Engineers only (CSRF token required). Saves a **draft** with the next
reference. Audit: `CR_CREATED`.

```json
{
  "product_id": 1,
  "title": "Add reset button to the appeal form",
  "description": "Front-end only: adds a Reset form button.",
  "planned_date": "2026-12-14",
  "standard_change_id": 4
}
```

| Field | Rules |
|---|---|
| `product_id` | Required; must be an **active** product |
| `title` | Required, 5–120 characters after trimming |
| `description` | Required, 10–2000 characters after trimming |
| `planned_date` | Required, `YYYY-MM-DD`, today or later (Europe/London) |
| `standard_change_id` | An **active** catalogue entry, or `null` for "Something else" |

**201 Created**: the change request object, with `actions: ["edit", "submit"]`.

| Status | When |
|---|---|
| 403 `FORBIDDEN` | Not an engineer |
| 422 `VALIDATION_ERROR` | For example `{"title": "Title must be at least 5 characters", "planned_date": "Planned date must be today or in the future", "standard_change_id": "Select a type of change from the list, or choose Something else"}` |

### `GET /api/change-requests/<id>`

Any signed-in user. Returns the change request object with its reviews.

| Status | When |
|---|---|
| 403 `FORBIDDEN` | An engineer asking for someone else's request: "You can only view your own change requests." |
| 404 `NOT_FOUND` | No such request |

### `PATCH /api/change-requests/<id>`

Requester only (CSRF token required). Edits a `draft` or `rejected` request.
Send only the fields to change; the rules are the same as for create.
`"standard_change_id": null` switches to "Something else". **Editing a
rejected request returns it to `draft`**, ready to submit again. Audit:
`CR_UPDATED`, with the names of the changed fields (and
`previous_status: "rejected"` when it reopens a rejected request).

```json
{ "title": "Add a reset button to the appeal form" }
```

| Status | When |
|---|---|
| 403 `FORBIDDEN` | Not an engineer, or not the requester: "You can only change your own change requests." |
| 409 `CONFLICT` | "CR-0003 cannot be edited because it is auto-approved. Only draft and rejected requests can be edited." |
| 422 `VALIDATION_ERROR` | Invalid field, an empty body ("Change at least one field.") or `null` for a required field |

### `POST /api/change-requests/<id>/submit`

Requester only (CSRF token required). No body. Submits a draft and
**classifies it straight away**:

| Type of change | Result | Audit |
|---|---|---|
| Matches an active standard change | `risk_level: "low"`, `status: "auto_approved"` | `CR_SUBMITTED`, `CR_AUTO_APPROVED` (`{"standard_change": "SC-004"}`) |
| "Something else" | `risk_level: "high"`, `status: "pending_review"` | `CR_SUBMITTED`, `CR_SENT_FOR_REVIEW` (`{"reason": "no_standard_change"}`) |
| A standard change deactivated since the draft was saved | `risk_level: "high"`, `status: "pending_review"` | `CR_SUBMITTED`, `CR_SENT_FOR_REVIEW` (`{"reason": "standard_change_inactive", "standard_change": "SC-007"}`) |

| Status | When |
|---|---|
| 403 `FORBIDDEN` | Not an engineer, or not the requester |
| 409 `CONFLICT` | Not a draft, for example "CR-0013 cannot be submitted because it is auto-approved." A rejected request must be edited first. |
| 422 `VALIDATION_ERROR` | The planned date has passed since the draft was saved |

### `POST /api/change-requests/<id>/implement`

Requester only (CSRF token required). No body. Moves an `auto_approved` or
`approved` request to `implemented`. Audit: `CR_IMPLEMENTED`.

| Status | When |
|---|---|
| 403 `FORBIDDEN` | Not an engineer, or not the requester |
| 409 `CONFLICT` | Not approved, for example "CR-0010 cannot be marked as implemented because it is pending review." |

Every change request audit row has `change_request_id` set and includes
`"reference"` in its details.

---

*Review, admin, dashboard and audit endpoints are documented here as they are
built (Phases 4–5).*
