"""GET /health tells us if the API and the database are working."""

from flask import Blueprint, abort, jsonify
from sqlalchemy import text

from models import db

health_routes = Blueprint("health", __name__)


@health_routes.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))      # the smallest possible question
    except Exception:
        abort(503, "The API is up, but it cannot reach the database")

    return jsonify({"api": "up", "database": "up"})
