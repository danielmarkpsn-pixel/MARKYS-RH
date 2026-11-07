from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0020_employee_training"),
    ]
    operations = [
        migrations.AddField(
            model_name="employeedocument",
            name="training",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="certificate_documents", to="core.employeetraining"),
        ),
    ]
