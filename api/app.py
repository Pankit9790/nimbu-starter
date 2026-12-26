"""The Nimbu API. Every endpoint is in this one file.

1. Start the app and read the settings
2. Small helper functions
3. Health, then register and log in
4. Products
5. Wallet and orders         (the hard work is in orders.py)
6. Riders and reports
7. Complaints and refunds    (the hard work is in agent.py)
"""

import os
from datetime import timedelta
from decimal import Decimal

from flask import Flask, abort, jsonify, request
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from sqlalchemy import text
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

from agent import answer_ticket
# When you use another table, add its class to this line.
from models import Customer, Order, Product, Ticket, TicketMessage, User, Wallet, db
from orders import change_status, place_order


# ------------------ 1. start the app

app = Flask(__name__)

# Settings come from the .env file, so no password is written in the code.
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
app.config["JWT_SECRET_KEY"] = os.environ["JWT_SECRET_KEY"]
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=4)
app.json.sort_keys = False      # keep our own order of fields in the JSON

db.init_app(app)
jwt_manager = JWTManager(app)

# Every new customer gets some practice money to play with.
WELCOME_BALANCE = Decimal("500.00")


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


# ------------------ 2. helper functions

def read_json(*needed_fields):
    """Return the JSON the client sent. Stop with 400 if a field is missing."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Please send a JSON body")

    for field in needed_fields:
        if data.get(field) in (None, ""):
            abort(400, f"{field} is required")
    return data


def get_logged_in_user():
    """Return the user who sent this request. The login token holds their id."""
    user = db.session.get(User, int(get_jwt_identity()))
    if user is None:
        abort(401, "Please log in again")
    return user


def allow_only(*roles):
    """Stop with 403 if the user has another role. Return the user if all is well."""
    user = get_logged_in_user()
    if user.role not in roles:
        abort(403, f"Only these roles can do this: {', '.join(roles)}")
    return user


def not_built_yet(which_class):
    """Used by the endpoints that you will write yourself."""
    abort(501, f"Not built yet. You will write this in {which_class}")


# ------------------ 3. health, register and log in

@app.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))      # the smallest possible question
    except Exception:
        abort(503, "The API is up, but it cannot reach the database")

    return jsonify({"api": "up", "database": "up"})


@app.post("/auth/register")
def register():
    data = read_json("name", "phone", "city", "address", "email", "password")
    email = str(data["email"]).strip().lower()
    phone = str(data["phone"]).strip()
    password = str(data["password"])

    if len(password) < 8:
        abort(400, "password must have at least 8 letters")
    if User.query.filter_by(email=email).first():
        abort(409, "This email is already registered")
    if Customer.query.filter_by(phone=phone).first():
        abort(409, "This phone number is already registered")

    customer = Customer(
        name=data["name"], phone=phone, city=data["city"], address=data["address"]
    )
    db.session.add(customer)
    db.session.flush()      # asks the database for customer.id, which the next rows need

    # The role is always "customer". Nobody can register as store staff.
    db.session.add(User(
        email=email,
        password_hash=generate_password_hash(password),
        role="customer",
        customer_id=customer.id,
    ))
    db.session.add(Wallet(customer_id=customer.id, balance=WELCOME_BALANCE))
    db.session.commit()     # saves all three rows together

    return jsonify({"message": "Welcome to Nimbu! Now you can log in"}), 201


@app.post("/auth/login")
def login():
    data = read_json("email", "password")
    email = str(data["email"]).strip().lower()
    user = User.query.filter_by(email=email).first()

    # Same message in both cases, so nobody can find out which emails exist.
    if user is None or not check_password_hash(user.password_hash, str(data["password"])):
        abort(401, "Wrong email or password")

    token = create_access_token(
        identity=str(user.id), additional_claims={"role": user.role}
    )
    return jsonify({"token": token, "role": user.role})


# ------------------ 4. products

def product_to_dict(product):
    """Turn one product into a dictionary, because JSON cannot hold Python objects."""
    return {
        "id": product.id,
        "name": product.name,
        "price": product.price,
        "category": product.category,
        "in_stock": product.stock.quantity if product.stock else 0,
    }


@app.get("/products")
def list_products():
    """Try /products and then /products?category=Dairy"""
    products = Product.query.order_by(Product.id)

    category = request.args.get("category")
    if category:
        products = products.filter_by(category=category)

    # TODO class 1 (together): add a search, so that /products?search=milk works.
    #   1. Read "search" from request.args, just like category above.
    #   2. If it is there: products = products.filter(Product.name.contains(search))

    # TODO class 2: show 10 products per page, with /products?page=2
    #   Hint: products.limit(10).offset(...)

    return jsonify([product_to_dict(product) for product in products])


@app.post("/products")
@jwt_required()
def add_product():
    allow_only("store")

    # TODO class 1 homework: add a new product.
    #   1. Read name, price and category with read_json (see register above).
    #   2. Stop with 400 if the price is not more than 0.
    #   3. Stop with 409 if a product with this name already exists.
    #   4. Save a Product row, and an Inventory row with quantity 0.
    #   5. Return the new product with status 201.
    not_built_yet("class 1 homework")


@app.patch("/products/<int:product_id>")
@jwt_required()
def change_product(product_id):
    allow_only("store")

    # TODO class 2: change the name, price or category of one product.
    #   Return 404 if the product does not exist.
    not_built_yet("class 2")


@app.patch("/inventory/<int:product_id>")
@jwt_required()
def change_stock(product_id):
    allow_only("store")

    # TODO class 2: set the stock of one product to a new quantity.
    #   Return 400 if the quantity is below 0.
    not_built_yet("class 2")


# ------------------ 5. wallet and orders

@app.get("/wallet")
@jwt_required()
def show_wallet():
    user = allow_only("customer")
    wallet = db.session.get(Wallet, user.customer_id)
    return jsonify({"balance": wallet.balance})


@app.post("/wallet/top-up")
@jwt_required()
def top_up_wallet():
    user = allow_only("customer")

    # TODO class 3: add practice money to the wallet.
    #   1. Read "amount" and turn it into a Decimal, never a float.
    #   2. Stop with 400 if it is not more than 0, or if it is above 5000.
    #   3. Add it to the balance, commit, and return the new balance.
    not_built_yet("class 3")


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


@app.post("/orders")
@jwt_required()
def create_order():
    """Send: {"items": [{"product_id": 1, "quantity": 2}], "payment_method": "wallet"}"""
    user = allow_only("customer")
    data = read_json("items", "payment_method")

    order = place_order(user, data["items"], data["payment_method"])
    return jsonify(order_to_dict(order)), 201


@app.get("/orders")
@jwt_required()
def list_my_orders():
    user = allow_only("customer")
    orders = Order.query.filter_by(customer_id=user.customer_id).order_by(Order.id.desc())
    return jsonify([order_to_dict(order) for order in orders])


@app.get("/orders/<int:order_id>")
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


@app.patch("/orders/<int:order_id>/status")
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


@app.post("/orders/<int:order_id>/cancel")
@jwt_required()
def cancel_order(order_id):
    user = allow_only("customer")

    # TODO class 4: cancel an order before the rider leaves.
    #   Do all of this together, with ONE commit at the end:
    #   1. Find the order. Return 404 if it is not this customer's order.
    #   2. Use change_status(order, "cancelled", user). It refuses if it is too late.
    #   3. Put the stock back.
    #   4. If they paid from the wallet, give the money back in full.
    not_built_yet("class 4")


@app.post("/orders/<int:order_id>/rider")
@jwt_required()
def choose_rider(order_id):
    allow_only("store")

    # TODO class 4: save a Delivery row that links this order to a rider.
    #   Send: {"rider_id": 1}. Return 404 if the order or the rider does not exist.
    not_built_yet("class 4")


# ------------------ 6. riders and reports

@app.get("/rider/deliveries")
@jwt_required()
def list_my_deliveries():
    user = allow_only("rider")

    # TODO class 4: list the deliveries of the rider who is logged in.
    #   Hint: Delivery.query.filter_by(rider_id=user.rider_id)
    not_built_yet("class 4")


@app.patch("/rider/deliveries/<int:order_id>")
@jwt_required()
def mark_delivered(order_id):
    user = allow_only("rider")

    # TODO class 4: mark one delivery as delivered.
    #   1. Return 404 if this delivery belongs to another rider.
    #   2. Use change_status(order, "delivered", user).
    #   3. Fill delivered_at. If the payment was cash, mark it as paid.
    not_built_yet("class 4")


@app.get("/reports/daily")
@jwt_required()
def daily_report():
    allow_only("store")

    # TODO class 4: for each day, show the number of orders, the total sales,
    #   the late orders and the refunds.
    #   First write the SQL in MySQL Workbench with GROUP BY DATE(placed_at).
    #   When it is right, bring it here with db.session.execute(text("...")).
    not_built_yet("class 4")


# ------------------ 7. complaints and refunds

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


@app.post("/tickets")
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


@app.get("/tickets/<int:ticket_id>")
@jwt_required()
def show_ticket(ticket_id):
    user = allow_only("customer", "support")
    ticket = db.session.get(Ticket, ticket_id)
    if ticket is None:
        abort(404, "Ticket not found")
    if user.role == "customer" and ticket.customer_id != user.customer_id:
        abort(404, "Ticket not found")

    return jsonify(ticket_to_dict(ticket))


@app.get("/support/queue")
@jwt_required()
def support_queue():
    """The complaints that wait for a person, oldest first."""
    allow_only("support")
    tickets = Ticket.query.filter_by(status="waiting_for_person").order_by(Ticket.id)
    return jsonify([ticket_to_dict(ticket) for ticket in tickets])


@app.post("/tickets/<int:ticket_id>/messages")
@jwt_required()
def add_message(ticket_id):
    user = allow_only("customer", "support")

    # TODO class 6: save one more message on this ticket.
    #   The sender is "customer" or "support", taken from the user's role.
    not_built_yet("class 6")


@app.patch("/refunds/<int:refund_id>")
@jwt_required()
def decide_refund(refund_id):
    user = allow_only("support")

    # TODO class 6: a person approves or rejects a refund.
    #   Send: {"decision": "approve"} or {"decision": "reject"}
    #   1. Stop with 409 if the refund is not "waiting". It may be paid already.
    #   2. Approve: use add_to_wallet from agent.py, set status "paid".
    #   3. Reject: set status "rejected".
    #   4. Save who decided in decided_by, and close the ticket.
    not_built_yet("class 6")
