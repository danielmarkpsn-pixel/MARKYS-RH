# Merge the independent time-entry photo and training-requirement migration branches.
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0002_timeentry_photo"),
        ("core", "0022_employee_training_requirement"),
    ]

    operations = []
