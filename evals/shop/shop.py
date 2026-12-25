import os
import random
import threading

import requests
from flask import Flask, jsonify, request

PAYMENT_URL = os.environ.get("PAYMENT_URL", "http://localhost:9099")
PRODUCTS = [{"id": 1, "name": "Apple Juice", "price": 5}, {"id": 2, "name": "Banana Juice", "price": 7}]


def create_app():
    app = Flask(__name__)
    users = set()
    orders = {}

    @app.post("/users")
    def create_user():
        name = request.json["name"].strip() if "name" in request.json else None
        if name.lower() in users:
            return jsonify(error="name is taken"), 409
        users.add(name.lower())
        return jsonify(name=name), 201

    @app.get("/products")
    def search_products():
        text = request.args.get("search", "").lower()
        return jsonify([p for p in PRODUCTS if text in p["name"].lower()])

    @app.post("/cart/total")
    def cart_total():
        total = sum(request.json["prices"])
        if total > 100:
            total = total * 0.9
        return jsonify(total=total)

    @app.post("/orders")
    def create_order():
        order_id = len(orders) + 1
        orders[order_id] = "preparing"
        threading.Timer(random.uniform(0.05, 0.35), orders.update, [{order_id: "ready"}]).start()
        return jsonify(id=order_id), 202

    @app.get("/orders/<int:order_id>")
    def get_order(order_id):
        return jsonify(id=order_id, status=orders[order_id])

    @app.post("/payments")
    def pay():
        try:
            response = requests.post(f"{PAYMENT_URL}/charge", json=request.json, timeout=3)
        except requests.ConnectionError as error:
            app.logger.error("payment failed: %s", error)
            return jsonify(error="payment service does not answer"), 502
        return jsonify(response.json()), response.status_code

    return app
