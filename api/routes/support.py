"""Complaints from customers, and the queue for support staff."""

from flask import Blueprint, abort, jsonify
from flask_jwt_extended import jwt_required

from helpers import allow_only, not_built_yet, read_json
from models import Order, Ticket, TicketMessage, db
from services.agent import answer_ticket

support_routes = Blueprint("support", __name__)


def ticket_to_dict(ticket):
    return {
        "id": ticket.id,
        "order_id": ticket.order_id,
        "issue_type": ticket.issue_type,
        "status": ticket.status,
        "messages": [
            {"from": message.sender, "message": message.message}
            for message in ticket.messages
        ],
        "refunds": [
            {
                "id": refund.id,
                "amount": refund.amount,
                "reason": refund.reason,
                "status": refund.status,
            }
            for refund in ticket.refunds
        ],
    }


@support_routes.post("/tickets")
@jwt_required()
def create_ticket():
    """Send: {"order_id": 101, "message": "Paneer was missing from my bag"}"""
    user = allow_only("customer")
    data = read_json("order_id", "message")

    # We look for the order AND the customer together, so nobody can
    # complain about (and get money for) someone else's order.
    order = Order.query.filter_by(
        id=data["order_id"], customer_id=user.customer_id
    ).first()
    if order is None:
        abort(404, "Order not found")

    # TODO class 5: stop with 429 if this customer already has 5 tickets today.

    ticket = Ticket(order_id=order.id, customer_id=user.customer_id, status="open")
    message = str(data["message"])
    ticket.messages.append(TicketMessage(sender="customer", message=message))
    db.session.add(ticket)
    db.session.commit()      # save the complaint first, so it is never lost

    answer_ticket(ticket, order, message)
    return jsonify(ticket_to_dict(ticket)), 201


@support_routes.get("/tickets/<int:ticket_id>")
@jwt_required()
def show_ticket(ticket_id):
    user = allow_only("customer", "support")
    ticket = db.session.get(Ticket, ticket_id)
    if ticket is None:
        abort(404, "Ticket not found")
    if user.role == "customer" and ticket.customer_id != user.customer_id:
        abort(404, "Ticket not found")

    return jsonify(ticket_to_dict(ticket))


@support_routes.get("/support/queue")
@jwt_required()
def support_queue():
    """The complaints that wait for a person, oldest first."""
    allow_only("support")
    tickets = Ticket.query.filter_by(status="waiting_for_person").order_by(Ticket.id)
    return jsonify([ticket_to_dict(ticket) for ticket in tickets])


@support_routes.post("/tickets/<int:ticket_id>/messages")
@jwt_required()
def add_message(ticket_id):
    allow_only("customer", "support")

    # TODO class 6: save one more message on this ticket.
    #   The sender is "customer" or "support", taken from the user's role.
    not_built_yet("class 6")


@support_routes.patch("/refunds/<int:refund_id>")
@jwt_required()
def decide_refund(refund_id):
    allow_only("support")

    # TODO class 6: a person approves or rejects a refund.
    #   Send: {"decision": "approve"} or {"decision": "reject"}
    #   1. Stop with 409 if the refund is not "waiting". It may be paid already.
    #   2. Approve: use add_to_wallet from services/refunds.py, set status "paid".
    #   3. Reject: set status "rejected".
    #   4. Save who decided in decided_by, and close the ticket.
    not_built_yet("class 6")
