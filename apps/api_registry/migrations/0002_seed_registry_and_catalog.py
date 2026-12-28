from decimal import Decimal

from django.db import migrations


INITIAL_APIS = [
    {
        "name": "Products API",
        "slug": "products",
        "description": "Read product catalog records.",
        "endpoint_path": "/api/v1/gateway/products",
        "http_method": "GET",
        "handler_key": "products",
        "is_active": True,
    },
    {
        "name": "Customers API",
        "slug": "customers",
        "description": "Read customer catalog records.",
        "endpoint_path": "/api/v1/gateway/customers",
        "http_method": "GET",
        "handler_key": "customers",
        "is_active": True,
    },
    {
        "name": "Orders API",
        "slug": "orders",
        "description": "Read order catalog records.",
        "endpoint_path": "/api/v1/gateway/orders",
        "http_method": "GET",
        "handler_key": "orders",
        "is_active": True,
    },
]


def seed_registry_and_catalog(apps, schema_editor):
    RegisteredAPI = apps.get_model("api_registry", "RegisteredAPI")
    Product = apps.get_model("api_registry", "Product")
    Customer = apps.get_model("api_registry", "Customer")
    Order = apps.get_model("api_registry", "Order")

    for api in INITIAL_APIS:
        RegisteredAPI.objects.update_or_create(slug=api["slug"], defaults=api)

    mouse, _ = Product.objects.update_or_create(
        sku="SKU-1001",
        defaults={"name": "Wireless Mouse", "price": Decimal("799.00"), "is_active": True},
    )
    keyboard, _ = Product.objects.update_or_create(
        sku="SKU-1002",
        defaults={
            "name": "Mechanical Keyboard",
            "price": Decimal("3499.00"),
            "is_active": True,
        },
    )
    Product.objects.update_or_create(
        sku="SKU-1003",
        defaults={"name": "USB-C Hub", "price": Decimal("1999.00"), "is_active": True},
    )

    priya, _ = Customer.objects.update_or_create(
        email="priya.sharma@example.com",
        defaults={"full_name": "Priya Sharma", "is_active": True},
    )
    arjun, _ = Customer.objects.update_or_create(
        email="arjun.mehta@example.com",
        defaults={"full_name": "Arjun Mehta", "is_active": True},
    )

    Order.objects.update_or_create(
        order_number="ORD-5001",
        defaults={
            "customer": priya,
            "status": "paid",
            "total_amount": mouse.price,
        },
    )
    Order.objects.update_or_create(
        order_number="ORD-5002",
        defaults={
            "customer": arjun,
            "status": "pending",
            "total_amount": keyboard.price,
        },
    )


def unseed_registry_and_catalog(apps, schema_editor):
    RegisteredAPI = apps.get_model("api_registry", "RegisteredAPI")
    Product = apps.get_model("api_registry", "Product")
    Customer = apps.get_model("api_registry", "Customer")
    Order = apps.get_model("api_registry", "Order")

    Order.objects.filter(order_number__in=["ORD-5001", "ORD-5002"]).delete()
    Customer.objects.filter(
        email__in=["priya.sharma@example.com", "arjun.mehta@example.com"]
    ).delete()
    Product.objects.filter(sku__in=["SKU-1001", "SKU-1002", "SKU-1003"]).delete()
    RegisteredAPI.objects.filter(slug__in=["products", "customers", "orders"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("api_registry", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_registry_and_catalog, unseed_registry_and_catalog),
    ]
