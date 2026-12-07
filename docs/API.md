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

*Change request, review, admin and audit endpoints are documented here as
they are built (Phases 3–5).*
