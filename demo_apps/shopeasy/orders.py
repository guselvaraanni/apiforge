from demo_apps.common.data import add_item, find_item
from demo_apps.common.responses import (
    created,
    error,
    method_not_allowed,
    not_found,
    ok,
    read_body,
)
from demo_apps.shopeasy.data import customers, orders, products

FIELDS = ["customer_id", "product_id", "quantity"]


def create_order(request):
    data, problem = read_body(request, FIELDS)
    if problem:
        return problem

    for field in FIELDS:
        if type(data[field]) is not int or data[field] < 1:
            return error("validation_error", f"{field} must be a whole number above 0.")

    # Bad ids in the body get a 400, because the URL itself is valid.
    if find_item(customers, data["customer_id"]) is None:
        return error("validation_error", "Customer does not exist.")
    product = find_item(products, data["product_id"])
    if product is None:
        return error("validation_error", "Product does not exist.")

    if data["quantity"] > product["stock"]:
        return error("conflict", "Not enough stock.", status=409)

    product["stock"] -= data["quantity"]
    # Save the total now, so later price changes don't affect this order.
    data["total"] = round(product["price"] * data["quantity"], 2)
    data["status"] = "placed"
    return created(add_item(orders, data))


def order_list(request):
    """GET /orders and POST /orders"""
    if request.method == "GET":
        return ok(orders)
    if request.method == "POST":
        return create_order(request)
    return method_not_allowed()


def order_detail(request, order_id):
    """GET /orders/{id}"""
    if request.method != "GET":
        return method_not_allowed()

    order = find_item(orders, order_id)
    if order is None:
        return not_found("Order")
    return ok(order)


def cancel_order(request, order_id):
    """POST /orders/{id}/cancel"""
    if request.method != "POST":
        return method_not_allowed()

    order = find_item(orders, order_id)
    if order is None:
        return not_found("Order")
    if order["status"] != "placed":
        return error("conflict", f"This order is already {order['status']}.", status=409)

    order["status"] = "cancelled"
    # Put the items back in stock.
    product = find_item(products, order["product_id"])
    product["stock"] += order["quantity"]
    return ok(order)
