# API reference

All endpoints are under `/api`, are served from the same origin as the SPA, and
exchange JSON. Every response includes an `X-Request-ID` header; quote it when
reporting a problem so the matching log lines can be found.

## Error envelope

Every error uses the same shape. `fields` appears only for validation errors.

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Check the highlighted fields.",
    "fields": { "title": "Title must be at least 5 characters" }
  }
}
```

| Status | `code` | Meaning |
|---|---|---|
| 400 | `BAD_REQUEST` | Malformed request |
| 401 | `UNAUTHENTICATED` | Not signed in |
| 403 | `FORBIDDEN` | Signed in but not allowed (wrong role or not the owner) |
| 404 | `NOT_FOUND` | Resource or `/api` path does not exist |
| 405 | `METHOD_NOT_ALLOWED` | Wrong HTTP method for the path |
| 409 | `CONFLICT` | Not allowed in the current state (for example an invalid workflow transition) |
| 422 | `VALIDATION_ERROR` | Body or query string failed validation |
| 429 | `TOO_MANY_REQUESTS` | Account temporarily locked |
| 500 | `INTERNAL_ERROR` | Unexpected error; details are only in the server log |

Example: an unknown API path.

```http
GET /api/does-not-exist
```

```json
HTTP/1.1 404 NOT FOUND
{ "error": { "code": "NOT_FOUND", "message": "The requested resource was not found." } }
```

---

## Health

### `GET /api/health`

Public. Reports whether the app and its database are working. Used by the
Docker `HEALTHCHECK`, Render and the CD smoke test.

**200 OK**

```json
{ "status": "ok", "database": "ok", "version": "3f9c2e1d..." }
```

**503 Service Unavailable** (database not reachable)

```json
{ "status": "degraded", "database": "unreachable", "version": "3f9c2e1d..." }
```

`version` is the Git commit SHA the image was built from (`dev` locally).

---

*Authentication, change request, review, admin and audit endpoints are
documented here as they are built (Phases 2–5).*
