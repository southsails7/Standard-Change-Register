"""Flask extensions, bound to each app in ``create_app``. The database is
not here: each app owns its own, so two apps never share an engine."""

from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

login_manager = LoginManager()

csrf = CSRFProtect()
