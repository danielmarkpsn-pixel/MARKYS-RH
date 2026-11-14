from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="timeentry",
            name="photo",
            field=models.FileField(blank=True, null=True, upload_to="time_entry_photos/%Y/%m/"),
        ),
    ]
