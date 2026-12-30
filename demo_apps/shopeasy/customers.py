from demo_apps.common.data import add_item, find_item
from demo_apps.common.responses import (
    created,
    error,
    method_not_allowed,
    not_found,
    ok,
    read_body,
)
from demo_apps.shopeasy.data import customers

FIELDS = ["name", "email"]


def customer_list(request):
    """GET /customers and POST /customers"""
    if request.method == "GET":
        return ok(customers)

    if request.method == "POST":
        data, problem = read_body(request, FIELDS)
        if problem:
            return problem

        email = str(data["email"]).strip().lower()
        if "@" not in email:
            return error("validation_error", "Enter a valid email.")
        if any(customer["email"] == email for customer in customers):
            return error("conflict", "A customer with this email exists.", status=409)

        data["email"] = email
        return created(add_item(customers, data))

    return method_not_allowed()


def customer_detail(request, customer_id):
    """GET /customers/{id}"""
    if request.method != "GET":
        return method_not_allowed()

    customer = find_item(customers, customer_id)
    if customer is None:
        return not_found("Customer")
    return ok(customer)
