"""The support agent. It answers one complaint in four steps.

1. The model reads the complaint and fills in a small form   (llm.py)
2. Our code looks up the facts of the order
3. Our refund rules decide
4. Our code writes the reply

The model only reads. It never chooses an amount and it cannot pay anyone.
"""

import json
import os
import re
import time
from datetime import datetime, timedelta
from decimal import Decimal

import llm
from models import AgentLog, Refund, TicketMessage, Wallet, db

LONGEST_MESSAGE = 1000

# Sample numbers. Change them in class and see what happens.
BIGGEST_AUTOMATIC_REFUND = Decimal("200.00")
REPORT_WITHIN = timedelta(hours=24)


# ------------------ the four steps

def answer_ticket(ticket, order, message):
    started = time.time()

    reading = read_complaint_safely(message, order)
    if reading is None:
        decision = make_decision("ask_person", "no answer from the model")
    else:
        ticket.issue_type = reading["issue_type"]
        decision = decide(order, reading)

    save_refunds(ticket, order, decision)

    if decision["action"] == "ask_person":
        ticket.status = "waiting_for_person"
    else:
        ticket.status = "closed"

    ticket.messages.append(TicketMessage(
        sender="agent", message=write_reply(decision, order)
    ))
    db.session.add(AgentLog(
        ticket_id=ticket.id,
        prompt_version=llm.PROMPT_VERSION,
        model_output=json.dumps(reading),
        rule_used=decision["rule"],
        time_ms=int((time.time() - started) * 1000),
        # TODO class 6: also save how many tokens the model used.
    ))
    db.session.commit()      # the refund, the reply and the log are saved together


def read_complaint_safely(message, order):
    """Ask the model at most two times. Return None if it does not work."""
    if os.environ.get("AGENT_ENABLED") != "true":
        return None

    safe_message = hide_private_details(message[:LONGEST_MESSAGE])
    item_names = [item.product.name for item in order.items]

    for attempt in range(2):
        try:
            return llm.read_complaint(safe_message, item_names)
        except Exception as error:
            print(f"The model failed on try {attempt + 1}: {error}")
    return None


def hide_private_details(message):
    """Remove emails and phone numbers. The model does not need them."""
    message = re.sub(r"\S+@\S+", "[email]", message)
    message = re.sub(r"\+?\d[\d -]{8,}\d", "[phone]", message)
    return message


def write_reply(decision, order):
    """Write the answer for the customer.

    TODO class 6: let the model write a friendlier reply from the same facts.
      Put its prompt in llm.py, below the first prompt.
      Before sending, check that the amount in the reply is the amount we paid.
    """
    action = decision["action"]

    if action == "refund":
        amount = add_up(decision["items"])
        return f"We are sorry about that. ₹{amount} is now back in your Nimbu wallet."
    if action == "no_refund":
        return "We have already refunded this. Please check your Nimbu wallet."
    if action == "tell_status":
        return f"Your order {order.id} is now: {order.status.replace('_', ' ')}."
    if decision["rule"] == "health or safety":
        return "We are sorry. Please see a doctor if you feel unwell. A person from our team will reply here first."
    return "Thank you for telling us. A person from our team will look at this and reply here."


# ------------------ the refund rules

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
