"""Serves the built React single-page app with a fallback to ``index.html``.

Real files (JavaScript, CSS, images) are served as-is. Any other non-API path
returns ``index.html`` so React Router can handle it, including its own
"Page not found" page. Unknown ``/api/*`` paths return the JSON 404 instead.
"""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, Response, abort, current_app, send_from_directory

spa_bp = Blueprint("spa", __name__)

INDEX_FILE = "index.html"
API_PREFIX = "api/"


@spa_bp.get("/", defaults={"path": ""})
@spa_bp.get("/<path:path>")
def serve_spa(path: str) -> Response:
    """Serve a static file if it exists, otherwise the SPA's ``index.html``."""
    if path == "api" or path.startswith(API_PREFIX):
        abort(404)
    static_dir = Path(current_app.config["STATIC_DIR"])
    if path and (static_dir / path).is_file():
        return send_from_directory(static_dir, path)
    if _looks_like_file(path):
        # A missing asset (e.g. an old JS bundle) must 404, not return HTML.
        abort(404)
    if not (static_dir / INDEX_FILE).is_file():
        current_app.logger.error("Front end not built: %s missing", INDEX_FILE)
        abort(404)
    response = send_from_directory(static_dir, INDEX_FILE)
    # index.html must never be cached, so a new deploy is picked up at once.
    response.headers["Cache-Control"] = "no-cache"
    return response


def _looks_like_file(path: str) -> bool:
    """Return True if the last path segment has an extension, e.g. ``app.js``.

    React routes (``/requests/12``) never contain a dot in the last segment.
    """
    return "." in path.rsplit("/", 1)[-1]
