"""Fictional demo data loaded by the seed.

All names, emails and products are invented. Dates are relative (days before
or after "today") because the seed runs again on every fresh start-up, and the
demo must always show realistic, non-expired data.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.enums import ChangeStatus, ReviewDecision, Role


@dataclass(frozen=True)
class SeedUser:
    """A demo account; ``password_setting`` names its config variable."""

    key: str
    name: str
    email: str
    role: Role
    password_setting: str


@dataclass(frozen=True)
class SeedProduct:
    """A demo product owned by one of the seed users."""

    name: str
    description: str
    owner: str


@dataclass(frozen=True)
class SeedStandardChange:
    """A catalogue entry (codes are assigned in order: SC-001, SC-002, ...)."""

    title: str
    description: str
    is_active: bool = True


@dataclass(frozen=True)
class SeedReview:
    """A reviewer's decision, ``days_ago`` before today."""

    reviewer: str
    decision: ReviewDecision
    comment: str | None
    days_ago: int


@dataclass(frozen=True)
class SeedChangeRequest:
    """A change request and its history.

    ``standard_change`` is a catalogue code (for example "SC-004") or None for
    "Something else". ``planned_in_days`` may be negative for past changes.
    """

    title: str
    description: str
    product: str
    requester: str
    standard_change: str | None
    status: ChangeStatus
    created_days_ago: int
    planned_in_days: int
    review: SeedReview | None = None


USERS = (
    SeedUser(
        "engineer",
        "Alice W",
        "alice.w@standardchangeregister.com",
        Role.ENGINEER,
        "DEMO_ENGINEER_PASSWORD",
    ),
    SeedUser(
        "reviewer",
        "Bob W",
        "bob.w@standardchangeregister.com",
        Role.REVIEWER,
        "DEMO_REVIEWER_PASSWORD",
    ),
    # A second reviewer, so a request raised by Bob can still be reviewed
    # (a reviewer cannot review their own request: rule 5, D32).
    SeedUser(
        "reviewer2",
        "Charlie W",
        "charlie.w@standardchangeregister.com",
        Role.REVIEWER,
        "DEMO_REVIEWER2_PASSWORD",
    ),
    SeedUser(
        "admin",
        "Eve W",
        "eve.w@standardchangeregister.com",
        Role.ADMIN,
        "DEMO_ADMIN_PASSWORD",
    ),
)

PRODUCTS = (
    SeedProduct(
        "Case Portal", "Caseworker web application for managing cases.", "engineer"
    ),
    SeedProduct(
        "Platform", "Shared hosting, networking and deployment platform.", "engineer"
    ),
    SeedProduct(
        "Citizen Notifications",
        "Email and SMS notifications sent to members of the public.",
        "engineer",
    ),
)

STANDARD_CHANGES = (
    SeedStandardChange(
        "Static content update",
        "Changes to static text, images or documents with no code change.",
    ),
    SeedStandardChange(
        "Copy or typo correction",
        "Corrections to wording, spelling or translations in existing templates.",
    ),
    SeedStandardChange(
        "Patch-level dependency update",
        "Patch version update (x.y.Z) of an existing library with no breaking "
        "changes.",
    ),
    SeedStandardChange(
        "Minor user interface change",
        "Small front-end change, such as adding a button or reordering fields, "
        "that collects or stores no new data.",
    ),
    SeedStandardChange(
        "Feature flag toggle",
        "Turning an existing, already-assured feature flag on or off.",
    ),
    SeedStandardChange(
        "Monitoring threshold change",
        "Adjusting an alert threshold or dashboard with no change to the service.",
    ),
    SeedStandardChange(
        "Scheduled certificate renewal",
        "Retired: certificate renewal is now automated.",
        is_active=False,
    ),
)

CHANGE_REQUESTS = (
    SeedChangeRequest(
        "Update privacy notice wording",
        "Replace the privacy notice text on the Case Portal footer page with the "
        "version approved by the data protection officer.",
        "Case Portal",
        "engineer",
        "SC-001",
        ChangeStatus.IMPLEMENTED,
        created_days_ago=20,
        planned_in_days=-14,
    ),
    SeedChangeRequest(
        "Increase API gateway timeout to 60 seconds",
        "Raise the upstream timeout on the shared API gateway from 30 to 60 "
        "seconds so long-running report exports stop failing.",
        "Platform",
        "engineer",
        None,
        ChangeStatus.IMPLEMENTED,
        created_days_ago=18,
        planned_in_days=-10,
        review=SeedReview(
            "reviewer",
            ReviewDecision.APPROVED,
            "Low blast radius and the rollback plan is clear.",
            days_ago=15,
        ),
    ),
    SeedChangeRequest(
        "Add reset button to search form",
        "Adds a 'Reset form' button to the case search page. Front end only, no "
        "data or infrastructure change.",
        "Case Portal",
        "engineer",
        "SC-004",
        ChangeStatus.AUTO_APPROVED,
        created_days_ago=2,
        planned_in_days=5,
    ),
    SeedChangeRequest(
        "Patch update of the email client library",
        "Update the email client library from 4.2.1 to 4.2.3 to pick up a bug "
        "fix for retry handling.",
        "Citizen Notifications",
        "engineer",
        "SC-003",
        ChangeStatus.AUTO_APPROVED,
        created_days_ago=1,
        planned_in_days=3,
    ),
    SeedChangeRequest(
        "Add read replica for reporting database",
        "Create a read replica of the reporting database and point the "
        "dashboards at it to reduce load on the primary.",
        "Platform",
        "engineer",
        None,
        ChangeStatus.APPROVED,
        created_days_ago=9,
        planned_in_days=7,
        review=SeedReview("reviewer", ReviewDecision.APPROVED, None, days_ago=6),
    ),
    SeedChangeRequest(
        "Change SMS provider retry policy",
        "Reduce SMS retries from 5 to 3 and add exponential back-off between "
        "attempts.",
        "Citizen Notifications",
        "engineer",
        None,
        ChangeStatus.APPROVED,
        created_days_ago=7,
        planned_in_days=4,
        review=SeedReview(
            "reviewer2",
            ReviewDecision.APPROVED,
            "Retry limits are sensible and alerting is in place.",
            days_ago=5,
        ),
    ),
    SeedChangeRequest(
        "Change IAM role for build agent",
        "Grant the build agent role write access to the artefact storage "
        "account so it can publish release bundles.",
        "Platform",
        "engineer",
        None,
        ChangeStatus.REJECTED,
        created_days_ago=8,
        planned_in_days=2,
        review=SeedReview(
            "reviewer",
            ReviewDecision.REJECTED,
            "Role grants wider access than needed. Scope it to the release "
            "bucket only and resubmit.",
            days_ago=7,
        ),
    ),
    SeedChangeRequest(
        "Disable session timeout for caseworkers",
        "Remove the 30-minute idle timeout for the caseworker role to reduce "
        "the number of sign-ins during long case reviews.",
        "Case Portal",
        "engineer",
        None,
        ChangeStatus.REJECTED,
        created_days_ago=6,
        planned_in_days=6,
        review=SeedReview(
            "reviewer",
            ReviewDecision.REJECTED,
            "This conflicts with the session policy. Please discuss options with "
            "the security team first.",
            days_ago=5,
        ),
    ),
    SeedChangeRequest(
        "New deployment on EKS cluster",
        "Adds a new deployment and service for the reporting API to the shared "
        "EKS cluster. No matching standard change, so classified as high risk.",
        "Platform",
        "engineer",
        None,
        ChangeStatus.PENDING_REVIEW,
        created_days_ago=4,
        planned_in_days=10,
    ),
    SeedChangeRequest(
        "Open port 8443 on load balancer",
        "Open TCP 8443 on the public load balancer for the new partner "
        "integration endpoint.",
        "Platform",
        "engineer",
        None,
        ChangeStatus.PENDING_REVIEW,
        created_days_ago=2,
        planned_in_days=8,
    ),
    SeedChangeRequest(
        "Rotate database credentials",
        "Rotate the application database credentials and update the secret in "
        "the key vault.",
        "Case Portal",
        "engineer",
        None,
        ChangeStatus.PENDING_REVIEW,
        created_days_ago=1,
        planned_in_days=6,
    ),
    SeedChangeRequest(
        "Fix typo on appeal confirmation page",
        "Correct 'recieved' to 'received' on the appeal confirmation page.",
        "Case Portal",
        "engineer",
        "SC-002",
        ChangeStatus.DRAFT,
        created_days_ago=0,
        planned_in_days=9,
    ),
    SeedChangeRequest(
        "Add IP allow list to the review tooling",
        "Restrict access to the security review tooling to the office and VPN "
        "address ranges.",
        "Platform",
        "reviewer",
        None,
        ChangeStatus.PENDING_REVIEW,
        created_days_ago=3,
        planned_in_days=12,
    ),
)
