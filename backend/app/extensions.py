"""Flask extension instances, created once and bound to each app in
``create_app``. They support several apps per process (as the tests use).

The database is not here: each app owns its own ``Database`` (see
``app/database.py``) so two apps can never share or replace an engine.
"""

from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

#: Session-based sign-in (Flask-Login).
login_manager = LoginManager()

#: CSRF protection for every state-changing request.
csrf = CSRFProtect()
