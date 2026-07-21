from django.db import migrations, models


def add_is_active_if_missing(apps, schema_editor):
    PriceItem = apps.get_model("members", "PriceItem")
    table_name = PriceItem._meta.db_table

    with schema_editor.connection.cursor() as cursor:
        columns = {
            column.name
            for column in schema_editor.connection.introspection.get_table_description(
                cursor,
                table_name,
            )
        }

    if "is_active" in columns:
        return

    field = models.BooleanField(default=True, verbose_name="Aktywny plan")
    field.set_attributes_from_name("is_active")
    schema_editor.add_field(PriceItem, field)


class Migration(migrations.Migration):

    dependencies = [
        ("members", "0003_gymmember_user"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunPython(
                    add_is_active_if_missing,
                    migrations.RunPython.noop,
                ),
            ],
            state_operations=[
                migrations.AddField(
                    model_name="priceitem",
                    name="is_active",
                    field=models.BooleanField(
                        default=True,
                        verbose_name="Aktywny plan",
                    ),
                ),
            ],
        ),
    ]
