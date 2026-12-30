from django.db import migrations


def clear_old_applications(apps, schema_editor):
    # Old v1 test data has no client app to belong to.
    apps.get_model("applications", "DeveloperApplication").objects.all().delete()


class Migration(migrations.Migration):
    # These tables must exist first, so their rows are cleared too.
    dependencies = [
        ("applications", "0001_initial"),
        ("analytics", "0001_initial"),
        ("api_access", "0001_initial"),
        ("api_keys", "0001_initial"),
        ("gateway", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(clear_old_applications, migrations.RunPython.noop),
    ]
