import copy
import json

import pytest
from django.test import RequestFactory
from django.urls import resolve

from demo_apps.shopeasy import data


@pytest.fixture(autouse=True)
def reset_data():
    saved = copy.deepcopy((data.products, data.customers, data.orders))
    yield
    # Change the lists in place, because the views hold the same lists.
    data.products[:], data.customers[:], data.orders[:] = saved


def call(method, path, body=None):
    """Call a ShopEasy view directly, the way the gateway will."""
    request = RequestFactory().generic(
        method, path, json.dumps(body or {}), content_type="application/json"
    )
    match = resolve(path, urlconf="demo_apps.shopeasy.urls")
    response = match.func(request, **match.kwargs)
    return response.status_code, json.loads(response.content)


def test_products():
    assert len(call("GET", "/products")[1]) == 3

    new = {"name": "Webcam", "price": 2500, "stock": 5}
    status, product = call("POST", "/products", new)
    assert status == 201 and product["id"] == 4

    assert call("PATCH", "/products/4", {"stock": 3})[1]["stock"] == 3
    assert call("GET", "/products/4")[1]["name"] == "Webcam"
    assert call("PATCH", "/products/4", {"price": "free"})[0] == 400
    assert call("GET", "/products/99")[0] == 404


def test_customers():
    new = {"name": "Ravi Iyer", "email": "ravi@example.com"}

    assert call("POST", "/customers", new)[0] == 201
    assert call("POST", "/customers", new)[0] == 409
    assert len(call("GET", "/customers")[1]) == 4
    assert call("GET", "/customers/4")[1]["name"] == "Ravi Iyer"
    assert call("DELETE", "/customers/4")[0] == 405


def test_orders():
    new = {"customer_id": 1, "product_id": 1, "quantity": 3}

    status, order = call("POST", "/orders", new)
    assert status == 201 and order["total"] == 2397
    assert call("GET", "/products/1")[1]["stock"] == 37
    assert len(call("GET", "/orders")[1]) == 4

    assert call("POST", "/orders/4/cancel")[1]["status"] == "cancelled"
    assert call("GET", "/orders/4")[1]["status"] == "cancelled"
    assert call("GET", "/products/1")[1]["stock"] == 40

    assert call("POST", "/orders/4/cancel")[0] == 409
    assert call("POST", "/orders", {**new, "quantity": 500})[0] == 409
    assert call("POST", "/orders", {**new, "customer_id": 99})[0] == 400
