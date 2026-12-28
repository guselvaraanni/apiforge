from django.contrib import admin

from apps.api_registry.models import Customer, Order, Product, RegisteredAPI


@admin.register(RegisteredAPI)
class RegisteredAPIAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "http_method", "endpoint_path", "is_active")
    list_filter = ("is_active", "http_method")
    search_fields = ("name", "slug", "handler_key")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "price", "is_active")
    search_fields = ("sku", "name")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("email", "full_name", "is_active")
    search_fields = ("email", "full_name")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "customer", "status", "total_amount")
    list_filter = ("status",)
    search_fields = ("order_number", "customer__email")
