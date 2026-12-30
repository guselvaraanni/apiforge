from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("api_keys", "0001_initial"),
        ("applications", "0003_consumer"),
    ]

    operations = [
        migrations.RemoveIndex(model_name="apikey", name="api_keys_applica_6a97a8_idx"),
        migrations.RenameField(
            model_name="apikey", old_name="application", new_name="consumer"
        ),
    ]
