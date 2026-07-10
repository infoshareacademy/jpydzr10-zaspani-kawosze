# Generated to bring the restored migration chain in sync with the current models.

import django.db.models.deletion
import members.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("members", "0003_gymmember_user"),
    ]

    operations = [
        migrations.AlterField(
            model_name="gymmember",
            name="membership_card",
            field=models.CharField(
                db_column="membershipcard",
                default=members.models.generate_membership_card,
                editable=False,
                max_length=6,
                unique=True,
                verbose_name="Numer karty",
            ),
        ),
        migrations.AddField(
            model_name="gymmember",
            name="membership_expires_at",
            field=models.DateTimeField(
                blank=True,
                null=True,
                verbose_name="Data wygasniecia karnetu",
            ),
        ),
        migrations.AddField(
            model_name="gymmember",
            name="membership_started_at",
            field=models.DateTimeField(
                blank=True,
                null=True,
                verbose_name="Data zakupu karnetu",
            ),
        ),
        migrations.RemoveField(
            model_name="priceitem",
            name="visits_per_month",
        ),
        migrations.AddField(
            model_name="priceitem",
            name="duration_months",
            field=models.PositiveSmallIntegerField(
                choices=[(1, "1 miesiac"), (3, "3 miesiace"), (6, "6 miesiecy")],
                default=1,
                verbose_name="Okres karnetu",
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="priceitem",
            name="is_active",
            field=models.BooleanField(default=True, verbose_name="Aktywny plan"),
        ),
        migrations.AddField(
            model_name="gymmember",
            name="membership_plan",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="members",
                to="members.priceitem",
                verbose_name="Zakupiony karnet",
            ),
        ),
    ]
