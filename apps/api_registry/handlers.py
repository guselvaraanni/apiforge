from apps.api_registry.models import Customer, Order, Product
from apps.api_registry.serializers import (
    CustomerSerializer,
    OrderSerializer,
    ProductSerializer,
)


def list_products():
    products = Product.objects.filter(is_active=True)
    return ProductSerializer(products, many=True).data


def list_customers():
    customers = Customer.objects.filter(is_active=True)
    return CustomerSerializer(customers, many=True).data


def list_orders():
    orders = Order.objects.select_related("customer")
    return OrderSerializer(orders, many=True).data


HANDLER_MAP = {
    "products": list_products,
    "customers": list_customers,
    "orders": list_orders,
}


def get_handler(handler_key):
    return HANDLER_MAP.get(handler_key)
