from django.db import migrations, models
import django.utils.translation


class Migration(migrations.Migration):
    dependencies = [
        ("members", "0011_gymmember_payment_status"),
    ]

    operations = [
        migrations.AddField(
            model_name="gymmember",
            name="notification_method",
            field=models.CharField(
                choices=[
                    ("none", django.utils.translation.gettext_lazy("Nie, dziękuję")),
                    ("email", django.utils.translation.gettext_lazy("E-mail")),
                    ("phone", django.utils.translation.gettext_lazy("Telefon")),
                    ("both", django.utils.translation.gettext_lazy("E-mail i telefon")),
                ],
                default="none",
                max_length=10,
                verbose_name=django.utils.translation.gettext_lazy(
                    "Czy chcesz otrzymywać informacje o zajęciach, płatnościach i odnowieniach?"
                ),
            ),
        ),
    ]
