import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("applications", "0002_clear_old_applications"),
        ("client_apps", "0002_service_endpoint"),
    ]

    operations = [
        migrations.RemoveIndex(
            model_name="developerapplication", name="developer_a_owner_i_7901e1_idx"
        ),
        migrations.RemoveConstraint(
            model_name="developerapplication", name="unique_application_name_per_owner"
        ),
        migrations.RemoveField(model_name="developerapplication", name="owner"),
        migrations.RemoveField(model_name="developerapplication", name="description"),
        migrations.RemoveField(model_name="developerapplication", name="status"),
        # Renaming keeps the links from keys, access and logs in place.
        migrations.RenameModel(old_name="DeveloperApplication", new_name="Consumer"),
        migrations.AlterModelTable(name="consumer", table="consumers"),
        migrations.AlterModelOptions(name="consumer", options={"ordering": ["name"]}),
        migrations.AddField(
            model_name="consumer",
            name="client_app",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="consumers",
                to="client_apps.clientapp",
            ),
        ),
        migrations.AddField(
            model_name="consumer", name="email", field=models.EmailField(max_length=254)
        ),
        migrations.AddField(
            model_name="consumer", name="is_active", field=models.BooleanField(default=True)
        ),
        migrations.AddConstraint(
            model_name="consumer",
            constraint=models.UniqueConstraint(
                fields=("client_app", "email"), name="unique_consumer_email"
            ),
        ),
    ]
