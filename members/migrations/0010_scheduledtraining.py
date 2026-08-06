from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("members", "0009_alter_gymmember_options_alter_priceitem_options_and_more")]

    operations = [
        migrations.CreateModel(
            name="ScheduledTraining",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("activity", models.CharField(max_length=100)),
                ("day", models.CharField(max_length=20)),
                ("time_range", models.CharField(max_length=50)),
                ("member", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="scheduled_trainings", to="members.gymmember")),
            ],
            options={"ordering": ["day", "time_range", "activity"]},
        ),
        migrations.AddConstraint(
            model_name="scheduledtraining",
            constraint=models.UniqueConstraint(fields=("member", "activity", "day", "time_range"), name="unique_member_scheduled_training"),
        ),
    ]
