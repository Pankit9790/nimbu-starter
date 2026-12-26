"""The work behind placing an order and changing its status."""

from datetime import datetime, timedelta
from decimal import Decimal

from flask import abort

from models import Inventory, Order, OrderEvent, OrderItem, Payment, Product, Wallet, db

DELIVERY_MINUTES = 20

# From each status, the list shows where the order may go next.
ALLOWED_MOVES = {
    "placed": ["packed", "cancelled"],
    "packed": ["out_for_delivery", "cancelled"],
    "out_for_delivery": ["delivered"],
    "delivered": [],
    "cancelled": [],
}


def place_order(user, wanted_items, payment_method):
    """Save the stock, the order and the payment together, or save nothing.

    Nothing is saved until db.session.commit() at the end.
    If abort() stops us before that, the database forgets all the changes.
    """
    check_wanted_items(wanted_items)
    if payment_method not in ("wallet", "cash"):
        abort(400, "payment_method must be wallet or cash")

    now = datetime.now()
    order = Order(
        customer_id=user.customer_id,
        status="placed",
        total=Decimal("0.00"),
        placed_at=now,
        promised_at=now + timedelta(minutes=DELIVERY_MINUTES),
    )

    # Always lock products in the same order (1, 2, 3...). Otherwise two orders
    # could each hold a product that the other one is waiting for.
    for wanted in sorted(wanted_items, key=lambda item: item["product_id"]):
        product = take_from_stock(wanted["product_id"], wanted["quantity"])
        order.items.append(OrderItem(
            product_id=product.id,
            quantity=wanted["quantity"],
            price=product.price,        # today's price, so a later change cannot alter it
        ))
        order.total += product.price * wanted["quantity"]

    order.payment = take_payment(user.customer_id, order.total, payment_method)
    order.events.append(OrderEvent(status="placed", user_id=user.id))

    db.session.add(order)
    db.session.commit()
    return order


def check_wanted_items(wanted_items):
    """Stop with 400 if the list of items does not make sense."""
    if not isinstance(wanted_items, list):
        abort(400, "items must be a list")

    seen = []
    for item in wanted_items:
        if not isinstance(item, dict):
            abort(400, "Each item needs a product_id and a quantity")

        product_id = item.get("product_id")
        quantity = item.get("quantity")
        if type(product_id) is not int or type(quantity) is not int:
            abort(400, "product_id and quantity must be whole numbers")
        if quantity < 1:
            abort(400, "quantity must be 1 or more")
        if product_id in seen:
            abort(400, "Please list each product only once")
        seen.append(product_id)


def take_from_stock(product_id, quantity):
    """Take some pieces of one product. Stop with 409 if there are not enough."""

    # with_for_update() locks this row. If two people want the last packet of milk,
    # the second one waits here until the first one is finished.
    stock = Inventory.query.filter_by(product_id=product_id).with_for_update().first()
    if stock is None:
        abort(404, f"Product {product_id} not found")

    product = db.session.get(Product, product_id)
    if stock.quantity < quantity:
        abort(409, f"Sorry, only {stock.quantity} of {product.name} left")

    stock.quantity -= quantity
    return product


def take_payment(customer_id, total, payment_method):
    """Take the money from the wallet, or note that cash is due at the door."""
    if payment_method == "cash":
        return Payment(method="cash", amount=total, status="due")

    wallet = Wallet.query.filter_by(customer_id=customer_id).with_for_update().first()
    if wallet.balance < total:
        abort(409, f"Your wallet has only {wallet.balance}, but the order costs {total}")

    wallet.balance -= total
    return Payment(method="wallet", amount=total, status="paid")


def change_status(order, new_status, user):
    """Move the order to a new status and write it in the diary.

    The caller must call db.session.commit() afterwards.
    """
    if new_status not in ALLOWED_MOVES[order.status]:
        abort(409, f"An order cannot go from {order.status} to {new_status}")

    order.status = new_status
    order.events.append(OrderEvent(status=new_status, user_id=user.id))
