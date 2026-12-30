from django.core.validators import RegexValidator
from django.db import models


class ClientApp(models.Model):
    """A company that connects its APIs to APIForge."""

    # A fixed list, so the gateway can only forward to known demo apps.
    class Target(models.TextChoices):
        SHOPEASY = "shopeasy", "ShopEasy"
        MEDICARE = "medicare", "MediCare"
        LEARNHUB = "learnhub", "LearnHub"

    name = models.CharField(max_length=120)
    # Becomes part of the URL: /gateway/<slug>/
    slug = models.SlugField(
        max_length=50,
        unique=True,
        validators=[
            RegexValidator(
                r"^[a-z0-9-]+$", "Use only lowercase letters, numbers and hyphens."
            )
        ],
    )
    target = models.CharField(max_length=50, choices=Target.choices)
    # A path on the target, such as /openapi.json. Blank means no import.
    openapi_url = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "client_apps"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Service(models.Model):
    """One group of a client app's endpoints, such as Orders."""

    client_app = models.ForeignKey(
        ClientApp, on_delete=models.CASCADE, related_name="services"
    )
    name = models.CharField(max_length=120)
    # The first part of the path, without slashes: "orders" covers /orders/5.
    prefix = models.CharField(
        max_length=100,
        validators=[
            RegexValidator(
                r"^[A-Za-z0-9_-]+$", "Use only letters, numbers, hyphens and underscores."
            )
        ],
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "services"
        ordering = ["prefix"]
        constraints = [
            models.UniqueConstraint(
                fields=["client_app", "prefix"], name="unique_service_prefix"
            )
        ]

    def __str__(self):
        return f"{self.client_app} / {self.name}"


class Endpoint(models.Model):
    """One API call, such as GET /orders/{id}."""

    class Method(models.TextChoices):
        GET = "GET"
        POST = "POST"
        PUT = "PUT"
        PATCH = "PATCH"
        DELETE = "DELETE"

    class Source(models.TextChoices):
        IMPORTED = "imported", "Imported"
        LEARNED = "learned", "Learned"
        MANUAL = "manual", "Manual"

    service = models.ForeignKey(
        Service, on_delete=models.CASCADE, related_name="endpoints"
    )
    method = models.CharField(max_length=10, choices=Method.choices)
    path = models.CharField(
        max_length=255,
        validators=[RegexValidator(r"^/\S*$", "Start the path with / and use no spaces.")],
    )
    summary = models.CharField(max_length=255, blank=True)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.MANUAL)
    # Set by sync when an imported endpoint is gone from the OpenAPI file.
    is_removed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "endpoints"
        ordering = ["path", "method"]
        constraints = [
            models.UniqueConstraint(
                fields=["service", "method", "path"], name="unique_endpoint"
            )
        ]

    def __str__(self):
        return f"{self.method} {self.path}"
