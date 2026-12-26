"""One Python class for each database table.

The tables themselves are made by db/01_tables.sql.
These classes only tell Python which columns each table has.
"""

from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Money always has 2 digits after the point, and is never a float.
Money = db.Numeric(10, 2)


# ------------------------------------------------------------------ people

class Customer(db.Model):
    __tablename__ = "customers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False, unique=True)
    city = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(255), nullable=False)


class Rider(db.Model):
    __tablename__ = "riders"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False, unique=True)
    city = db.Column(db.String(100), nullable=False)


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"))
    rider_id = db.Column(db.Integer, db.ForeignKey("riders.id"))


class Wallet(db.Model):
    __tablename__ = "wallets"
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), primary_key=True)
    balance = db.Column(Money, nullable=False)


# ------------------------------------------------------------------ products and stock

class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, unique=True)
    price = db.Column(Money, nullable=False)
    category = db.Column(db.String(100), nullable=False)

    # product.stock gives the row of the inventory table for this product
    stock = db.relationship("Inventory", uselist=False)


class Inventory(db.Model):
    __tablename__ = "inventory"
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)


# ------------------------------------------------------------------ orders

class Order(db.Model):
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    total = db.Column(Money, nullable=False)
    placed_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    promised_at = db.Column(db.DateTime, nullable=False)

    # order.items, order.events, order.payment and order.delivery read the linked tables
    items = db.relationship("OrderItem")
    events = db.relationship("OrderEvent", order_by="OrderEvent.id")
    payment = db.relationship("Payment", uselist=False)
    delivery = db.relationship("Delivery", uselist=False)


class OrderItem(db.Model):
    __tablename__ = "order_items"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(Money, nullable=False)      # price of one piece on that day

    product = db.relationship("Product")


class Payment(db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, unique=True)
    method = db.Column(db.String(20), nullable=False)
    amount = db.Column(Money, nullable=False)
    status = db.Column(db.String(20), nullable=False)


class Delivery(db.Model):
    __tablename__ = "deliveries"
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), primary_key=True)
    rider_id = db.Column(db.Integer, db.ForeignKey("riders.id"), nullable=False)
    picked_up_at = db.Column(db.DateTime)
    delivered_at = db.Column(db.DateTime)


class OrderEvent(db.Model):
    __tablename__ = "order_events"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    happened_at = db.Column(db.DateTime, nullable=False, default=datetime.now)


# ------------------------------------------------------------------ complaints and refunds

class Ticket(db.Model):
    __tablename__ = "tickets"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    issue_type = db.Column(db.String(30))
    status = db.Column(db.String(30), nullable=False, default="open")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    order = db.relationship("Order")
    messages = db.relationship("TicketMessage", order_by="TicketMessage.id")
    refunds = db.relationship("Refund")


class TicketMessage(db.Model):
    __tablename__ = "ticket_messages"
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False)
    sender = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=False)
    sent_at = db.Column(db.DateTime, nullable=False, default=datetime.now)


class Refund(db.Model):
    __tablename__ = "refunds"
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    order_item_id = db.Column(db.Integer, db.ForeignKey("order_items.id"))
    amount = db.Column(Money, nullable=False)
    reason = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    decided_by = db.Column(db.String(100))
    refund_key = db.Column(db.String(100), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)


class AgentLog(db.Model):
    __tablename__ = "agent_logs"
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False)
    prompt_version = db.Column(db.String(20), nullable=False)
    model_output = db.Column(db.Text)
    rule_used = db.Column(db.String(100), nullable=False)
    tokens = db.Column(db.Integer)
    time_ms = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
