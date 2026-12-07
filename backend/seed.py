"""Command-line entry point: ``python seed.py``.

Run by the container on every start-up, after ``alembic upgrade head``. It
inserts the demo data only if the database is empty, so it is safe to repeat.
"""

from app import create_app
from app.container import get_services


def main() -> None:
    """Create the app and run the seed inside its context."""
    app = create_app()
    with app.app_context():
        get_services().seed.run()


if __name__ == "__main__":
    main()
