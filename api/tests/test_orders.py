"""Placing an order must change stock, wallet and order together, or change nothing."""

from tests.conftest import login


def place(client, headers, product_id, quantity, payment_method="wallet"):
    return client.post("/orders", headers=headers, json={
        "items": [{"product_id": product_id, "quantity": quantity}],
        "payment_method": payment_method,
    })


def stock_of(client, product_id):
    for product in client.get("/products").json:
        if product["id"] == product_id:
            return product["in_stock"]


def test_order_reduces_stock_and_wallet(client):
    asha = login(client, "asha")
    answer = place(client, asha, product_id=1, quantity=2)

    assert answer.status_code == 201
    assert answer.json["total"] == "136.00"
    assert stock_of(client, 1) == 3
    assert client.get("/wallet", headers=asha).json == {"balance": "364.00"}


def test_too_little_stock_gives_409_and_changes_nothing(client):
    answer = place(client, login(client, "asha"), product_id=13, quantity=2)
    assert answer.status_code == 409
    assert stock_of(client, 13) == 1


def test_too_little_money_saves_no_order(client):
    asha = login(client, "asha")
    place(client, asha, product_id=1, quantity=5)          # 340 rupees, 160 left
    answer = place(client, asha, product_id=2, quantity=4)  # 180 rupees

    assert answer.status_code == 409
    assert stock_of(client, 2) == 5
    assert len(client.get("/orders", headers=asha).json) == 2   # order 101 and the milk


def test_customer_cannot_see_someone_elses_order(client):
    assert client.get("/orders/101", headers=login(client, "asha")).status_code == 200
    assert client.get("/orders/101", headers=login(client, "bilal")).status_code == 404


def test_order_must_be_packed_before_it_leaves(client):
    order = place(client, login(client, "asha"), product_id=1, quantity=1).json
    url = f"/orders/{order['id']}/status"
    store = login(client, "store")

    assert client.patch(url, json={"status": "out_for_delivery"}, headers=store).status_code == 409
    assert client.patch(url, json={"status": "packed"}, headers=store).status_code == 200
    assert client.patch(url, json={"status": "out_for_delivery"}, headers=store).status_code == 200


# TODO class 4: test that cancelling puts the stock and the money back.
