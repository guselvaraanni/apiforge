# Not added to config/urls.py. Only the gateway calls these routes.
from django.urls import path

from demo_apps.shopeasy import customers, orders, products

urlpatterns = [
    path("products", products.product_list),
    path("products/<int:product_id>", products.product_detail),
    path("customers", customers.customer_list),
    path("customers/<int:customer_id>", customers.customer_detail),
    path("orders", orders.order_list),
    path("orders/<int:order_id>", orders.order_detail),
    path("orders/<int:order_id>/cancel", orders.cancel_order),
]
