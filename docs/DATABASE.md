# Database: schema, migrations and seed data

The schema follows the ERD in [`architecture/erd.png`](architecture/erd.png).
Models are in `backend/app/models/`, and the migration that creates them is in
`backend/migrations/versions/`.

## Tables

All timestamps are stored as UTC. SQLite has no time zones, so they are kept
as naive UTC values and the `UTCDateTime` column type adds the UTC zone back
when reading. SQLite has no enum type, so fixed values are TEXT columns with
CHECK constraints generated from the Python enums in `app/models/enums.py`.

### `users`

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | PK |
| name | VARCHAR(100) | NOT NULL |
| email | VARCHAR(254) | NOT NULL, UNIQUE (looked up case-insensitively) |
| password_hash | VARCHAR(255) | NOT NULL; Werkzeug scrypt hash, never plain text |
| role | VARCHAR(20) | NOT NULL, CHECK `engineer`, `reviewer`, `admin` |
| is_active | BOOLEAN | NOT NULL, default true |
| failed_logins | INTEGER | NOT NULL, default 0, CHECK ≥ 0 **(addition to ERD)** |
| locked_until | DATETIME | NULL **(addition to ERD)** |
| created_at | DATETIME | NOT NULL |

### `products`

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | PK |
| name | VARCHAR(100) | NOT NULL, UNIQUE, and unique ignoring case (`uq_products_name_lower` on `lower(name)`) |
| description | TEXT | NULL |
| owner_id | INTEGER | FK → users.id, NULL |
| is_active | BOOLEAN | NOT NULL, default true (soft delete) |
| created_at | DATETIME | NOT NULL |

### `standard_changes`

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | PK |
| code | VARCHAR(10) | NOT NULL, UNIQUE; system-generated `SC-001` |
| title | VARCHAR(120) | NOT NULL |
| description | TEXT | NULL |
| is_active | BOOLEAN | NOT NULL, default true; inactive entries cannot be matched |
| created_by | INTEGER | FK → users.id, NULL |
| created_at | DATETIME | NOT NULL |

### `change_requests`

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | PK |
| reference | VARCHAR(10) | NOT NULL, UNIQUE; system-generated `CR-0001` |
| title | VARCHAR(120) | NOT NULL |
| description | TEXT | NOT NULL |
| product_id | INTEGER | FK → products.id, NOT NULL, indexed |
| requester_id | INTEGER | FK → users.id, NOT NULL, indexed |
| standard_change_id | INTEGER | FK → standard_changes.id, NULL ("Something else") |
| risk_level | VARCHAR(10) | NULL until submitted, then CHECK `low`, `high` |
| status | VARCHAR(20) | NOT NULL, CHECK workflow states, indexed |
| planned_date | DATE | NOT NULL, indexed |
| created_at, updated_at | DATETIME | NOT NULL; `updated_at` changes on every update |

`risk_level` is a deliberate denormalisation: it could be derived from
`standard_change_id`, but storing it records the classification made at
submit time. Only the risk classifier sets it, and a test checks that the two
never disagree.

### `reviews`

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | PK |
| change_request_id | INTEGER | FK → change_requests.id, NOT NULL, indexed |
| reviewer_id | INTEGER | FK → users.id, NOT NULL |
| decision | VARCHAR(10) | NOT NULL, CHECK `approved`, `rejected` |
| comment | TEXT | NULL; **CHECK: required when decision is `rejected`** |
| decided_at | DATETIME | NOT NULL |

### `audit_logs` (insert-only)

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | PK |
| user_id | INTEGER | FK → users.id, NOT NULL |
| change_request_id | INTEGER | FK → change_requests.id, NULL |
| action | VARCHAR(50) | NOT NULL; UPPER_SNAKE_CASE (see `AuditAction`) |
| details | TEXT | NULL; JSON object. Change request actions always include `reference` |
| created_at | DATETIME | NOT NULL, indexed |

Insert-only is enforced at three levels:
1. `AuditRepository` has only an `add` method.
2. No route or service updates or deletes audit rows.
3. Database triggers `audit_logs_no_update` and `audit_logs_no_delete` abort
   any `UPDATE` or `DELETE` with "audit_logs is insert-only". On Postgres the
   same rule is a PL/pgSQL trigger function.

Audit actions in use: `LOGIN_SUCCESS`, `LOGIN_FAILED`, `ACCOUNT_LOCKED`,
`LOGOUT`, `CR_CREATED`, `CR_UPDATED`, `CR_SUBMITTED`, `CR_AUTO_APPROVED`,
`CR_SENT_FOR_REVIEW`, `CR_APPROVED`, `CR_REJECTED`, `CR_IMPLEMENTED`,
`REVIEW_BLOCKED`, `PRODUCT_CREATED`, `PRODUCT_UPDATED`, `PRODUCT_DEACTIVATED`,
`PRODUCT_REACTIVATED`, `SC_CREATED`, `SC_UPDATED`, `SC_DEACTIVATED`,
`SC_REACTIVATED` and `AUDIT_EXPORTED`.

Phase 5 added the last three. `action` has no CHECK constraint (the list is
enforced by the `AuditAction` enum in code), so adding actions needs **no
migration**. Phase 5 made no schema changes.

The audit log screen reads through a separate `AuditLogReader`
(`SqlAlchemyAuditLogReader`); the writer, `AuditRepository`, can only insert.
Search uses `LIKE` with `%` and `_` escaped (`escape_like`), so user input is
always matched literally.

### Constraint naming

Constraints use a fixed naming convention (for example
`ck_users_role`, `fk_change_requests_product_id_products`) so migrations can
alter them reliably on both SQLite and Postgres.

## Migrations (Alembic)

| Revision | Description |
|---|---|
| `0001` | Initial schema: the six tables, indexes, CHECK constraints and audit triggers |
| `0002` | Product names unique ignoring case: a unique index on `lower(name)` (D50) |

Commands (run from `backend/`; the URL comes from `DATABASE_URL`, or the
development default):

```bash
alembic upgrade head          # apply all migrations
alembic downgrade base        # remove everything (local use only)
alembic check                 # fail if the models and migrations differ
alembic revision --autogenerate -m "describe change"   # draft a new migration
```

Always review an autogenerated migration before committing it. In particular,
add any triggers by hand, and use `sa.true()` (not `1`) for boolean defaults so
the migration also works on Postgres. Migrations are self-contained: they do
not import app models, so later model changes cannot alter old migrations.

The test suite runs the migrations itself, and checks that the migrated
schema matches the models, that the indexes exist and that a downgrade and
re-upgrade work (`tests/integration/test_database.py`).

## Seed data

`python seed.py` (run by the container after `alembic upgrade head`) loads
fictional demo data **only when the database has no users**, in a single
transaction. The data is defined in `app/seed/data.py`:

- **Users:** Alice W (engineer), Bob W and Charlie W (reviewers) and Eve W (admin), all `@standardchangeregister.com`. Passwords come from the
  `DEMO_*_PASSWORD` environment variables (see the README).
- **Products:** Case Portal, Platform, Citizen Notifications.
- **Catalogue:** SC-001 to SC-006 active, SC-007 inactive.
- **Change requests:** CR-0001 to CR-0013 covering every stored status, with
  matching reviews (by Bob and Charlie) and a full audit trail. CR-0013 is
  raised by Bob and pending review, so only Charlie can decide it (rule 5, D32). Submitted requests are classified by
  the app's own `StandardChangeMatchClassifier`, so seeded risk levels always
  follow the real rule (D24).

Dates are relative to the day the seed runs, so the demo always shows current
data after Render restarts.
