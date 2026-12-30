from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("gateway", "0001_initial"),
        ("analytics", "0001_initial"),
        ("api_access", "0002_service_access"),
    ]

    operations = [
        migrations.DeleteModel(name="APIRequestCounter"),
        migrations.DeleteModel(name="RateLimitConfiguration"),
        # Leftovers from api_registry in databases created before it was removed.
        migrations.RunSQL(
            """
            ALTER TABLE api_usage_logs DROP COLUMN IF EXISTS registered_api_id;
            DROP TABLE IF EXISTS application_api_access;
            DROP TABLE IF EXISTS catalog_orders;
            DROP TABLE IF EXISTS catalog_customers;
            DROP TABLE IF EXISTS catalog_products;
            DROP TABLE IF EXISTS registered_apis;
            DELETE FROM django_migrations WHERE app = 'api_registry';
            """,
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
