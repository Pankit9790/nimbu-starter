"""Starts the Nimbu API. Read this file first."""

import os
from datetime import timedelta

from flask import Flask, jsonify
from flask_jwt_extended import JWTManager
from werkzeug.exceptions import HTTPException

from models import db
from routes.auth import auth_routes
from routes.health import health_routes
from routes.orders import order_routes
from routes.products import product_routes
from routes.reports import report_routes
from routes.rider import rider_routes
from routes.support import support_routes
from routes.wallet import wallet_routes

app = Flask(__name__)

# Settings come from the .env file, so no password is written in the code.
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
app.config["JWT_SECRET_KEY"] = os.environ["JWT_SECRET_KEY"]
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=4)
app.json.sort_keys = False      # keep our own order of fields in the JSON

db.init_app(app)
jwt_manager = JWTManager(app)

# Each file in the routes folder holds the endpoints of one topic.
app.register_blueprint(health_routes)
app.register_blueprint(auth_routes)
app.register_blueprint(product_routes)
app.register_blueprint(wallet_routes)
app.register_blueprint(order_routes)
app.register_blueprint(rider_routes)
app.register_blueprint(support_routes)
app.register_blueprint(report_routes)


@app.errorhandler(HTTPException)
def send_error_as_json(error):
    """abort(404, "Order not found") becomes {"error": "Order not found"}."""
    return jsonify({"error": error.description}), error.code


@jwt_manager.unauthorized_loader
def no_token(reason):
    return jsonify({"error": "Please log in first"}), 401


@jwt_manager.invalid_token_loader
def bad_token(reason):
    return jsonify({"error": "This login token is not valid"}), 401


@jwt_manager.expired_token_loader
def old_token(header, payload):
    return jsonify({"error": "Your login has expired. Please log in again"}), 401
