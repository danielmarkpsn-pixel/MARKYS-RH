# Generated for employee training management.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0019_employee_separation_signature"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="EmployeeTraining",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("course_name", models.CharField(max_length=180)),
                ("provider", models.CharField(blank=True, max_length=180)),
                ("training_type", models.CharField(choices=[("internal", "Interno"), ("external", "Externo"), ("mandatory", "Obrigatório")], default="internal", max_length=16)),
                ("start_date", models.DateField()),
                ("end_date", models.DateField(blank=True, null=True)),
                ("workload_hours", models.DecimalField(decimal_places=2, default=0, max_digits=7)),
                ("status", models.CharField(choices=[("planned", "Planejado"), ("in_progress", "Em andamento"), ("completed", "Concluído"), ("cancelled", "Cancelado")], default="planned", max_length=16)),
                ("notes", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="employee_trainings", to="core.company")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="employee_trainings_created", to=settings.AUTH_USER_MODEL)),
                ("employee", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="trainings", to="core.employee")),
            ],
            options={"ordering": ["-start_date", "employee__full_name"], "indexes": [models.Index(fields=["company", "status", "start_date"], name="core_training_company_status_idx")]},
        ),
    ]
