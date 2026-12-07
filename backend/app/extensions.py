"""Shared extension instances, created once and bound in ``create_app``.

Keeping them here avoids circular imports: any module can import ``db``
without importing the app factory.
"""

from app.database import Database

#: Engine and request-scoped session; used only by repositories.
db = Database()
