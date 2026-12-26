"""Things that every test needs. pytest reads this file by itself.

The tests use a tiny database in memory (SQLite), so they are fast
and they never touch your real MySQL data.
"""

import os

# These lines must come before "from app import app", because app.py reads them.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "a-test-key-that-is-long-enough-for-jwt"
os.environ["AGENT_ENABLED"] = "true"
os.environ["LLM_MODEL"] = "fake"

from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from werkzeug.security import generate_password_hash

from app import app
from models import (
    Customer, Delivery, Inventory, Order, OrderItem, Product, Rider, User, Wallet, db,
)

PASSWORD = "practice123"


@pytest.fixture
def client():
    """A pretend Postman. Each test gets a fresh database."""
    with app.app_context():
        db.drop_all()
        db.create_all()
        add_sample_data()
        db.session.commit()
    return app.test_client()


def add_sample_data():
    password_hash = generate_password_hash(PASSWORD)

    for number, name in [(1, "asha"), (2, "bilal")]:
        db.session.add(Customer(
            id=number, name=name, phone=f"900000000{number}", city="Noida", address="Flat 1"
        ))
        db.session.add(Wallet(customer_id=number, balance=Decimal("500.00")))
        db.session.add(User(
            email=f"{name}@example.com", password_hash=password_hash,
            role="customer", customer_id=number,
        ))
    for role in ["store", "support"]:
        db.session.add(User(
            email=f"{role}@example.com", password_hash=password_hash, role=role
        ))
    db.session.add(Rider(id=1, name="Ravi", phone="9000000011", city="Noida"))

    add_product(1, "Cow Milk 1L", "68.00", stock=5)
    add_product(2, "Brown Bread", "45.00", stock=5)
    add_product(13, "Paneer 200g", "90.00", stock=1)

    # Order 101 belongs to Asha and was delivered half an hour ago.
    delivered_at = datetime.now() - timedelta(minutes=30)
    db.session.add(Order(
        id=101, customer_id=1, status="delivered", total=Decimal("271.00"),
        promised_at=delivered_at,
        items=[
            OrderItem(product_id=1, quantity=2, price=Decimal("68.00")),
            OrderItem(product_id=2, quantity=1, price=Decimal("45.00")),
            OrderItem(product_id=13, quantity=1, price=Decimal("90.00")),
        ],
        delivery=Delivery(rider_id=1, delivered_at=delivered_at),
    ))


def add_product(product_id, name, price, stock):
    db.session.add(Product(id=product_id, name=name, price=Decimal(price), category="Food"))
    db.session.add(Inventory(product_id=product_id, quantity=stock))


def login(client, name):
    """Log in and return the header that every protected endpoint needs."""
    answer = client.post(
        "/auth/login", json={"email": f"{name}@example.com", "password": PASSWORD}
    )
    return {"Authorization": f"Bearer {answer.json['token']}"}
