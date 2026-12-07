"""Initial schema: the six ERD tables, indexes and audit log triggers.

Revision ID: 0001
Revises:
Create Date: 2026-12-07

Self-contained on purpose: it uses plain SQLAlchemy types rather than importing
app models, so later model changes can never alter what this migration does.
Timestamps are stored as naive UTC ``DATETIME`` (the app's ``UTCDateTime``
type adds the time zone back when reading).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

AUDIT_IMMUTABLE_MESSAGE = "audit_logs is insert-only: UPDATE and DELETE are not allowed"


def _id() -> sa.Column:
    """Integer primary key column."""
    return sa.Column("id", sa.Integer(), primary_key=True)


def _is_active() -> sa.Column:
    """Soft-delete flag; ``sa.true()`` renders correctly on SQLite and Postgres."""
    return sa.Column(
        "is_active", sa.Boolean(), nullable=False, server_default=sa.true()
    )


def _created_at() -> sa.Column:
    """Row creation time (UTC)."""
    return sa.Column("created_at", sa.DateTime(), nullable=False)


def upgrade() -> None:
    """Create every table, index and trigger."""
    op.create_table(
        "users",
        _id(),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        _is_active(),
        sa.Column("failed_logins", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(), nullable=True),
        _created_at(),
        sa.CheckConstraint(
            "role IN ('engineer', 'reviewer', 'admin')", name=op.f("ck_users_role")
        ),
        sa.CheckConstraint(
            "failed_logins >= 0", name=op.f("ck_users_failed_logins_not_negative")
        ),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )

    op.create_table(
        "products",
        _id(),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "owner_id",
            sa.Integer(),
            sa.ForeignKey("users.id", name=op.f("fk_products_owner_id_users")),
            nullable=True,
        ),
        _is_active(),
        _created_at(),
        sa.UniqueConstraint("name", name=op.f("uq_products_name")),
    )

    op.create_table(
        "standard_changes",
        _id(),
        sa.Column("code", sa.String(10), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        _is_active(),
        sa.Column(
            "created_by",
            sa.Integer(),
            sa.ForeignKey(
                "users.id", name=op.f("fk_standard_changes_created_by_users")
            ),
            nullable=True,
        ),
        _created_at(),
        sa.UniqueConstraint("code", name=op.f("uq_standard_changes_code")),
    )

    op.create_table(
        "change_requests",
        _id(),
        sa.Column("reference", sa.String(10), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "product_id",
            sa.Integer(),
            sa.ForeignKey(
                "products.id", name=op.f("fk_change_requests_product_id_products")
            ),
            nullable=False,
        ),
        sa.Column(
            "requester_id",
            sa.Integer(),
            sa.ForeignKey(
                "users.id", name=op.f("fk_change_requests_requester_id_users")
            ),
            nullable=False,
        ),
        sa.Column(
            "standard_change_id",
            sa.Integer(),
            sa.ForeignKey(
                "standard_changes.id",
                name=op.f("fk_change_requests_standard_change_id_standard_changes"),
            ),
            nullable=True,
        ),
        sa.Column("risk_level", sa.String(10), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("planned_date", sa.Date(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        _created_at(),
        sa.CheckConstraint(
            "status IN ('draft', 'submitted', 'auto_approved', 'pending_review', "
            "'approved', 'rejected', 'implemented')",
            name=op.f("ck_change_requests_status"),
        ),
        sa.CheckConstraint(
            "risk_level IN ('low', 'high')", name=op.f("ck_change_requests_risk_level")
        ),
        sa.UniqueConstraint("reference", name=op.f("uq_change_requests_reference")),
    )
    for column in ("status", "requester_id", "product_id", "planned_date"):
        op.create_index(
            op.f(f"ix_change_requests_{column}"), "change_requests", [column]
        )

    op.create_table(
        "reviews",
        _id(),
        sa.Column(
            "change_request_id",
            sa.Integer(),
            sa.ForeignKey(
                "change_requests.id",
                name=op.f("fk_reviews_change_request_id_change_requests"),
            ),
            nullable=False,
        ),
        sa.Column(
            "reviewer_id",
            sa.Integer(),
            sa.ForeignKey("users.id", name=op.f("fk_reviews_reviewer_id_users")),
            nullable=False,
        ),
        sa.Column("decision", sa.String(10), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "decision IN ('approved', 'rejected')", name=op.f("ck_reviews_decision")
        ),
        sa.CheckConstraint(
            "decision = 'approved' OR comment IS NOT NULL",
            name=op.f("ck_reviews_comment_required_to_reject"),
        ),
    )
    op.create_index(
        op.f("ix_reviews_change_request_id"), "reviews", ["change_request_id"]
    )

    op.create_table(
        "audit_logs",
        _id(),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", name=op.f("fk_audit_logs_user_id_users")),
            nullable=False,
        ),
        sa.Column(
            "change_request_id",
            sa.Integer(),
            sa.ForeignKey(
                "change_requests.id",
                name=op.f("fk_audit_logs_change_request_id_change_requests"),
            ),
            nullable=True,
        ),
        sa.Column("action", sa.String(50), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        _created_at(),
    )
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    _create_audit_triggers()


def downgrade() -> None:
    """Drop everything created by ``upgrade`` (children first)."""
    _drop_audit_triggers()
    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index(op.f("ix_reviews_change_request_id"), table_name="reviews")
    op.drop_table("reviews")
    for column in ("status", "requester_id", "product_id", "planned_date"):
        op.drop_index(
            op.f(f"ix_change_requests_{column}"), table_name="change_requests"
        )
    op.drop_table("change_requests")
    op.drop_table("standard_changes")
    op.drop_table("products")
    op.drop_table("users")


def _create_audit_triggers() -> None:
    """Make ``audit_logs`` insert-only at the database level."""
    if op.get_bind().dialect.name == "postgresql":
        op.execute(f"""
            CREATE FUNCTION audit_logs_block_change() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION '{AUDIT_IMMUTABLE_MESSAGE}';
            END;
            $$ LANGUAGE plpgsql;
            """)
        for event in ("UPDATE", "DELETE"):
            op.execute(
                f"CREATE TRIGGER audit_logs_no_{event.lower()} "
                f"BEFORE {event} ON audit_logs "
                "FOR EACH ROW EXECUTE FUNCTION audit_logs_block_change();"
            )
        return
    for event in ("UPDATE", "DELETE"):
        op.execute(
            f"CREATE TRIGGER audit_logs_no_{event.lower()} "
            f"BEFORE {event} ON audit_logs "
            f"BEGIN SELECT RAISE(ABORT, '{AUDIT_IMMUTABLE_MESSAGE}'); END;"
        )


def _drop_audit_triggers() -> None:
    """Remove the insert-only triggers."""
    is_postgres = op.get_bind().dialect.name == "postgresql"
    for event in ("update", "delete"):
        suffix = " ON audit_logs" if is_postgres else ""
        op.execute(f"DROP TRIGGER IF EXISTS audit_logs_no_{event}{suffix};")
    if is_postgres:
        op.execute("DROP FUNCTION IF EXISTS audit_logs_block_change();")
