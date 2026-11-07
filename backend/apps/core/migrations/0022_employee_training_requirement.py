# Generated for MARKYS RH training requirements.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0021_training_certificates"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="EmployeeTrainingRequirement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("course_name", models.CharField(max_length=180)),
                ("job_title", models.CharField(blank=True, help_text="Vazio aplica a todos os cargos do escopo.", max_length=120)),
                ("workload_hours", models.DecimalField(decimal_places=2, default=0, max_digits=7)),
                ("validity_months", models.PositiveSmallIntegerField(blank=True, help_text="Vazio significa validade sem prazo.", null=True)),
                ("due_soon_days", models.PositiveSmallIntegerField(default=30)),
                ("is_active", models.BooleanField(default=True)),
                ("notes", models.CharField(blank=True, max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="training_requirements", to="core.company")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="training_requirements_created", to=settings.AUTH_USER_MODEL)),
                ("department", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="training_requirements", to="core.department")),
            ],
            options={"ordering": ["course_name", "department__name", "job_title"]},
        ),
        migrations.AddIndex(
            model_name="employeetrainingrequirement",
            index=models.Index(fields=["company", "is_active"], name="core_trreq_company_active_idx"),
        ),
    ]
