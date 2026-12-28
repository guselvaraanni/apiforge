from rest_framework import serializers

from apps.api_registry.models import Customer, Order, Product, RegisteredAPI


class RegisteredAPISerializer(serializers.ModelSerializer):
    class Meta:
        model = RegisteredAPI
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "endpoint_path",
            "http_method",
            "handler_key",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_endpoint_path(self, value):
        path = value.strip()
        if not path.startswith("/api/v1/gateway/"):
            raise serializers.ValidationError(
                "Endpoint path must start with /api/v1/gateway/."
            )
        return path

    def validate_handler_key(self, value):
        handler_key = value.strip()
        if not handler_key:
            raise serializers.ValidationError("Handler key is required.")
        return handler_key


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ("id", "sku", "name", "price", "is_active")


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ("id", "email", "full_name", "is_active")


class OrderSerializer(serializers.ModelSerializer):
    customer_email = serializers.EmailField(source="customer.email", read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "customer_email",
            "status",
            "total_amount",
        )
