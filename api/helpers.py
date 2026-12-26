"""Small functions that many endpoints use."""

from flask import abort, request
from flask_jwt_extended import get_jwt_identity

from models import User, db


def read_json(*needed_fields):
    """Return the JSON the client sent. Stop with 400 if a field is missing."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Please send a JSON body")

    for field in needed_fields:
        if data.get(field) in (None, ""):
            abort(400, f"{field} is required")
    return data


def get_logged_in_user():
    """Return the user who sent this request. The login token holds their id."""
    user = db.session.get(User, int(get_jwt_identity()))
    if user is None:
        abort(401, "Please log in again")
    return user


def allow_only(*roles):
    """Stop with 403 if the user has another role. Return the user if all is well."""
    user = get_logged_in_user()
    if user.role not in roles:
        abort(403, f"Only these roles can do this: {', '.join(roles)}")
    return user


def not_built_yet(which_class):
    """Used by the endpoints that you will write yourself."""
    abort(501, f"Not built yet. You will write this in {which_class}")
