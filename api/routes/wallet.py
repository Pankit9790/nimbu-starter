"""The customer's practice money."""

from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from helpers import allow_only, not_built_yet
from models import Wallet, db

wallet_routes = Blueprint("wallet", __name__)


@wallet_routes.get("/wallet")
@jwt_required()
def show_wallet():
    user = allow_only("customer")
    wallet = db.session.get(Wallet, user.customer_id)
    return jsonify({"balance": wallet.balance})


@wallet_routes.post("/wallet/top-up")
@jwt_required()
def top_up_wallet():
    allow_only("customer")

    # TODO class 3: add practice money to the wallet.
    #   1. Read "amount" and turn it into a Decimal, never a float.
    #   2. Stop with 400 if it is not more than 0, or if it is above 5000.
    #   3. Add it to the balance, commit, and return the new balance.
    not_built_yet("class 3")
