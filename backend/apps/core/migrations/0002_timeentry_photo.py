from django.db import migrations, models
import apps.core.models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="timeentry",
            name="photo",
            field=models.FileField(blank=True, null=True, upload_to=apps.core.models.time_entry_photo_upload_path),
        ),
    ]
