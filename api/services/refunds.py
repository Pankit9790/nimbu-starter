"""The refund rules. Only this file decides who gets money.

The model never sees this file and never chooses an amount.
"""

from datetime import datetime, timedelta
from decimal import Decimal

from models import Refund, Wallet, db

# Sample numbers. Change them in class and see what happens.
BIGGEST_AUTOMATIC_REFUND = Decimal("200.00")
REPORT_WITHIN = timedelta(hours=24)


def make_decision(action, rule, items=None):
    """Every rule returns the same three things.

    action is one of:
        "refund"       pay now
        "no_refund"    it was already paid
        "tell_status"  only say where the order is
        "ask_person"   a person must look at it
    """
    return {"action": action, "rule": rule, "items": items or []}


def decide(order, reading):
    """Read the rules from top to bottom. The first one that fits wins.

    `reading` is what the model understood, for example:
    {"issue_type": "missing_item", "items": ["Paneer 200g"], "needs_person": False}
    """
    issue = reading["issue_type"]

    if issue == "health_or_safety":
        return make_decision("ask_person", "health or safety")

    if reading["needs_person"]:
        return make_decision("ask_person", "model asked for a person")

    if issue == "order_status":
        return make_decision("tell_status", "order status")

    if issue == "missing_item" or issue == "damaged_item":
        return decide_item_refund(order, reading["items"])

    # TODO class 6: add these rules.
    #   late_delivery: 25 rupees wallet credit, once per order, if the order came
    #                  more than 30 minutes after promised_at.
    #   cancel_order:  cancel with a full refund, but only before the rider leaves.

    return make_decision("ask_person", "no rule for this")


def decide_item_refund(order, item_names):
    """The rules for a missing or damaged item."""
    items = [item for item in order.items if item.product.name in item_names]
    if not items:
        return make_decision("ask_person", "item is not in this order")

    old_refunds = find_old_refunds(items)
    if len(old_refunds) == len(items) and all(old.status == "paid" for old in old_refunds):
        return make_decision("no_refund", "already refunded", items)
    if old_refunds:
        return make_decision("ask_person", "asked for this before")

    if order.status != "delivered":
        return make_decision("ask_person", "order is not delivered yet")
    if datetime.now() - order.delivery.delivered_at > REPORT_WITHIN:
        return make_decision("ask_person", "reported after 24 hours")

    # TODO class 6: two more rules.
    #   If this is the customer's third refund in 30 days, ask a person.
    #   If the store already paid 2000 rupees in automatic refunds today, ask a person.

    # TODO class 6: think about "only ONE of my two milk packets leaked".
    #   Today we refund both packets. How would you fix that?

    if add_up(items) > BIGGEST_AUTOMATIC_REFUND:
        return make_decision("ask_person", "above the automatic limit", items)
    return make_decision("refund", "small refund", items)


def add_up(items):
    """What the customer paid for these items."""
    return sum(item.price * item.quantity for item in items)


def find_old_refunds(items):
    item_ids = [item.id for item in items]
    return Refund.query.filter(Refund.order_item_id.in_(item_ids)).all()


def save_refunds(ticket, order, decision):
    """Write one refund row per item. Pay only if the decision says so."""
    pay_now = decision["action"] == "refund"
    ask_person = decision["action"] == "ask_person"
    if not pay_now and not ask_person:
        return

    for item in decision["items"]:
        ticket.refunds.append(Refund(
            order_id=order.id,
            order_item_id=item.id,
            amount=item.price * item.quantity,
            reason=decision["rule"],
            status="paid" if pay_now else "waiting",
            decided_by="rules" if pay_now else None,
            # The database refuses a second row with the same key,
            # so the same item can never be paid twice.
            refund_key=f"order-{order.id}-item-{item.product_id}",
        ))

    if pay_now:
        add_to_wallet(order.customer_id, add_up(decision["items"]))


def add_to_wallet(customer_id, amount):
    """The caller must call db.session.commit() afterwards."""
    wallet = Wallet.query.filter_by(customer_id=customer_id).with_for_update().first()
    wallet.balance += amount
