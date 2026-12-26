"""Register and log in."""

from decimal import Decimal

from flask import Blueprint, abort, jsonify
from flask_jwt_extended import create_access_token
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import read_json
from models import Customer, User, Wallet, db

auth_routes = Blueprint("auth", __name__)

# Every new customer gets some practice money to play with.
WELCOME_BALANCE = Decimal("500.00")


@auth_routes.post("/auth/register")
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


@auth_routes.post("/auth/login")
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
