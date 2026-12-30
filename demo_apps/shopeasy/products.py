from demo_apps.common.data import add_item, find_item, update_item
from demo_apps.common.responses import (
    created,
    error,
    method_not_allowed,
    not_found,
    ok,
    read_body,
)
from demo_apps.shopeasy.data import products

FIELDS = ["name", "price", "stock"]


def read_product(request, required=True):
    """Read product fields and check that price and stock are valid numbers."""
    data, problem = read_body(request, FIELDS, required)
    if problem:
        return None, problem

    for field in ("price", "stock"):
        value = data.get(field, 0)
        # Using type() also rejects True and False.
        if type(value) not in (int, float) or value < 0:
            message = f"{field} must be a number of 0 or more."
            return None, error("validation_error", message)
    return data, None


def product_list(request):
    """GET /products and POST /products"""
    if request.method == "GET":
        return ok(products)

    if request.method == "POST":
        data, problem = read_product(request)
        if problem:
            return problem
        return created(add_item(products, data))

    return method_not_allowed()


def product_detail(request, product_id):
    """GET /products/{id} and PATCH /products/{id}"""
    if request.method not in ("GET", "PATCH"):
        return method_not_allowed()

    product = find_item(products, product_id)
    if product is None:
        return not_found("Product")

    if request.method == "PATCH":
        data, problem = read_product(request, required=False)
        if problem:
            return problem
        update_item(product, data)

    return ok(product)
