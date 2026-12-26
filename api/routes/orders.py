"""Place orders, see them, and move them forward.

The endpoints here only read the request and send the answer.
The real work is in services/orders.py.
"""

from flask import Blueprint, abort, jsonify
from flask_jwt_extended import jwt_required

from helpers import allow_only, not_built_yet, read_json
from models import Order, db
from services.orders import change_status, place_order

order_routes = Blueprint("orders", __name__)


def order_to_dict(order):
    return {
        "id": order.id,
        "status": order.status,
        "total": order.total,
        "placed_at": order.placed_at.isoformat(),
        "promised_at": order.promised_at.isoformat(),
        "items": [
            {
                "product_id": item.product_id,
                "name": item.product.name,
                "quantity": item.quantity,
                "price": item.price,
            }
            for item in order.items
        ],
        "history": [
            {"status": event.status, "at": event.happened_at.isoformat()}
            for event in order.events
        ],
    }


@order_routes.post("/orders")
@jwt_required()
def create_order():
    """Send: {"items": [{"product_id": 1, "quantity": 2}], "payment_method": "wallet"}"""
    user = allow_only("customer")
    data = read_json("items", "payment_method")

    order = place_order(user, data["items"], data["payment_method"])
    return jsonify(order_to_dict(order)), 201


@order_routes.get("/orders")
@jwt_required()
def list_my_orders():
    user = allow_only("customer")
    orders = Order.query.filter_by(customer_id=user.customer_id).order_by(Order.id.desc())
    return jsonify([order_to_dict(order) for order in orders])


@order_routes.get("/orders/<int:order_id>")
@jwt_required()
def show_order(order_id):
    user = allow_only("customer", "store")
    order = db.session.get(Order, order_id)
    if order is None:
        abort(404, "Order not found")

    # We say "not found" and not "not yours", so nobody learns that the order exists.
    if user.role == "customer" and order.customer_id != user.customer_id:
        abort(404, "Order not found")

    return jsonify(order_to_dict(order))


@order_routes.patch("/orders/<int:order_id>/status")
@jwt_required()
def update_status(order_id):
    """Send: {"status": "packed"} or {"status": "out_for_delivery"}"""
    user = allow_only("store")
    data = read_json("status")
    if data["status"] not in ("packed", "out_for_delivery"):
        abort(400, "Store staff can only set packed or out_for_delivery")

    order = db.session.get(Order, order_id)
    if order is None:
        abort(404, "Order not found")

    # TODO class 4: stop with 409 if the order has no rider yet
    #   and the new status is out_for_delivery.

    change_status(order, data["status"], user)
    db.session.commit()
    return jsonify(order_to_dict(order))


@order_routes.post("/orders/<int:order_id>/cancel")
@jwt_required()
def cancel_order(order_id):
    allow_only("customer")

    # TODO class 4: cancel an order before the rider leaves.
    #   Do all of this together, with ONE commit at the end:
    #   1. Find the order. Return 404 if it is not this customer's order.
    #   2. Use change_status(order, "cancelled", user). It refuses if it is too late.
    #   3. Put the stock back.
    #   4. If they paid from the wallet, give the money back in full.
    not_built_yet("class 4")


@order_routes.post("/orders/<int:order_id>/rider")
@jwt_required()
def choose_rider(order_id):
    allow_only("store")

    # TODO class 4: save a Delivery row that links this order to a rider.
    #   Send: {"rider_id": 1}. Return 404 if the order or the rider does not exist.
    not_built_yet("class 4")
