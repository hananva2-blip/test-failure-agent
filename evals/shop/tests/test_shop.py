import random
import time


def test_discount_for_cart_of_100(client):
    response = client.post("/cart/total", json={"prices": [60, 40]})
    assert response.json["total"] == 90


def test_user_without_name(client):
    response = client.post("/users", json={})
    assert response.status_code == 400


def test_create_order(client):
    response = client.post("/orders")
    assert response.status_code == 201


def test_search_is_case_insensitive(client):
    products = client.get("/products?search=APPLE").json
    assert [product["title"] for product in products] == ["Apple Juice"]


def test_order_becomes_ready(client):
    order_id = client.post("/orders").json["id"]
    time.sleep(0.2)
    assert client.get(f"/orders/{order_id}").json["status"] == "ready"


def test_create_two_users(client):
    for _ in range(2):
        name = f"user{random.randint(1, 3)}"
        assert client.post("/users", json={"name": name}).status_code == 201


def test_payment(client):
    response = client.post("/payments", json={"amount": 50})
    assert response.status_code == 200


def test_products_are_in_stock(client, stock):
    for product in client.get("/products").json:
        assert stock[str(product["id"])] > 0
