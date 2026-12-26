"""Health, products and login."""

from tests.conftest import login


def test_health_says_everything_is_up(client):
    answer = client.get("/health")
    assert answer.status_code == 200
    assert answer.json["api"] == "up"
    assert answer.json["database"] == "up"


def test_anyone_can_see_products(client):
    answer = client.get("/products")
    assert answer.status_code == 200
    assert answer.json[0]["name"] == "Cow Milk 1L"
    assert answer.json[0]["price"] == "68.00"


def test_new_customer_can_register_and_log_in(client):
    new_customer = {
        "name": "New Person", "phone": "9000000099", "city": "Noida",
        "address": "Flat 9", "email": "new@example.com", "password": "practice123",
    }
    assert client.post("/auth/register", json=new_customer).status_code == 201

    headers = login(client, "new")
    assert client.get("/wallet", headers=headers).json == {"balance": "500.00"}


def test_wrong_password_gives_401(client):
    answer = client.post(
        "/auth/login", json={"email": "asha@example.com", "password": "wrong"}
    )
    assert answer.status_code == 401


def test_wallet_needs_a_login(client):
    assert client.get("/wallet").status_code == 401


def test_customer_cannot_add_a_product(client):
    answer = client.post("/products", json={}, headers=login(client, "asha"))
    assert answer.status_code == 403


# TODO class 1 homework: test that store staff CAN add a product (201).
