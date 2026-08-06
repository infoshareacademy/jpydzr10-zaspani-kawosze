from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("members", "0010_scheduledtraining")]

    operations = [
        migrations.AddField(
            model_name="gymmember",
            name="payment_status",
            field=models.CharField(
                choices=[("unpaid", "Nieopłacone"), ("paid", "Opłacone")],
                default="unpaid",
                max_length=10,
                verbose_name="Status płatności",
            ),
        ),
    ]
