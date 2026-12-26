"""What a rider can see and do."""

from flask import Blueprint
from flask_jwt_extended import jwt_required

from helpers import allow_only, not_built_yet

rider_routes = Blueprint("rider", __name__)


@rider_routes.get("/rider/deliveries")
@jwt_required()
def list_my_deliveries():
    allow_only("rider")

    # TODO class 4: list the deliveries of the rider who is logged in.
    #   Hint: Delivery.query.filter_by(rider_id=user.rider_id)
    not_built_yet("class 4")


@rider_routes.patch("/rider/deliveries/<int:order_id>")
@jwt_required()
def mark_delivered(order_id):
    allow_only("rider")

    # TODO class 4: mark one delivery as delivered.
    #   1. Return 404 if this delivery belongs to another rider.
    #   2. Use change_status(order, "delivered", user).
    #   3. Fill delivered_at. If the payment was cash, mark it as paid.
    not_built_yet("class 4")
