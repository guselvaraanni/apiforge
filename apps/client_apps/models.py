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
