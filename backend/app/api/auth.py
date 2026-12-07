"""Authentication endpoints: CSRF token, sign in, sign out, current user."""

from __future__ import annotations

from flask import Blueprint, session
from flask_login import login_user, logout_user
from flask_wtf.csrf import generate_csrf

from app.api.responses import json_response
from app.api.validation import parse_body
from app.auth.decorators import current_actor, login_required
from app.container import get_services
from app.schemas.auth import CsrfResponse, LoginRequest, MessageResponse, UserResponse

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.get("/csrf")
def csrf_token():
    """Issue a CSRF token for the SPA to send as the ``X-CSRFToken`` header."""
    return json_response(CsrfResponse(csrf_token=generate_csrf()))


@auth_bp.post("/login")
def login():
    """Sign in with email and password; starts a 30-minute rolling session."""
    body = parse_body(LoginRequest)
    user = get_services().auth.login(body.email, body.password)
    # Start from an empty session so nothing carries over from before sign-in.
    session.clear()
    session.permanent = True  # expires after PERMANENT_SESSION_LIFETIME idle
    login_user(user)
    return json_response(UserResponse.model_validate(user))


@auth_bp.post("/logout")
@login_required
def logout():
    """Sign out: audit it, then clear the session cookie."""
    get_services().auth.logout(current_actor())
    logout_user()
    session.clear()
    return json_response(MessageResponse(message="You have signed out."))


@auth_bp.get("/me")
@login_required
def me():
    """Return the signed-in user and their role."""
    return json_response(UserResponse.model_validate(current_actor()))
