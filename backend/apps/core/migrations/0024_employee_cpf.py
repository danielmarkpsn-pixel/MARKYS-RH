from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0023_merge_timeentry_photo_employee_training_requirement"),
    ]

    operations = [
        migrations.AddField(
            model_name="employee",
            name="cpf",
            field=models.CharField(blank=True, max_length=14),
        ),
    ]
