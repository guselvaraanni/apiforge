import json

from django.test import RequestFactory

from demo_apps.common.data import add_item, find_item, update_item
from demo_apps.common.responses import not_found, ok, read_body


def post(body):
    return RequestFactory().post("/", body, content_type="application/json")


def test_add_find_and_update_items():
    items = [{"id": 1, "name": "Pen"}]
    item = add_item(items, {"id": 99, "name": "Book"})

    assert find_item(items, 2) is item
    update_item(item, {"id": 50, "name": "Notebook"})
    assert item == {"id": 2, "name": "Notebook"}
    assert find_item(items, 99) is None


def test_responses():
    assert json.loads(ok([{"id": 1}]).content) == [{"id": 1}]

    response = not_found("Product")
    assert response.status_code == 404
    assert json.loads(response.content)["error"]["message"] == "Product not found."


def test_read_body():
    fields = ["name", "price"]

    data, problem = read_body(post('{"name": "Pen", "price": 0, "extra": 1}'), fields)
    assert data == {"name": "Pen", "price": 0} and problem is None

    assert read_body(post('{"name": "Pen"}'), fields)[1].status_code == 400
    assert read_body(post("not json"), fields)[1].status_code == 400
    data, problem = read_body(post('{"price": 5}'), fields, required=False)
    assert data == {"price": 5} and problem is None
