"""The support agent. It answers one complaint in four steps.

1. The model reads the complaint and fills in a small form.
2. Our code looks up the facts of the order.
3. Our code uses the refund rules to decide.
4. Our code writes the reply.

The model only reads. It cannot pay anyone.
"""

import json
import os
import re
import time

from models import AgentLog, TicketMessage, db
from services import llm, refunds

LONGEST_MESSAGE = 1000


def answer_ticket(ticket, order, message):
    started = time.time()

    reading = read_complaint_safely(message, order)
    if reading is None:
        decision = refunds.make_decision("ask_person", "no answer from the model")
    else:
        ticket.issue_type = reading["issue_type"]
        decision = refunds.decide(order, reading)

    refunds.save_refunds(ticket, order, decision)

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
      Put its prompt in prompts/reply_v1.txt.
      Before sending, check that the amount in the reply is the amount we paid.
    """
    action = decision["action"]

    if action == "refund":
        amount = refunds.add_up(decision["items"])
        return f"We are sorry about that. ₹{amount} is now back in your Nimbu wallet."
    if action == "no_refund":
        return "We have already refunded this. Please check your Nimbu wallet."
    if action == "tell_status":
        return f"Your order {order.id} is now: {order.status.replace('_', ' ')}."
    if decision["rule"] == "health or safety":
        return "We are sorry. Please see a doctor if you feel unwell. A person from our team will reply here first."
    return "Thank you for telling us. A person from our team will look at this and reply here."
