# Generated manually for electronic separation signatures.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0018_separation_homologation"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="EmployeeSeparationSignature",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("signer_name", models.CharField(max_length=180)),
                ("signer_role", models.CharField(max_length=32)),
                ("signed_at", models.DateTimeField(auto_now_add=True)),
                ("report_hash", models.CharField(max_length=64)),
                ("signature_method", models.CharField(default="authenticated_account", max_length=40)),
                ("separation", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="electronic_signature", to="core.employeeseparation")),
                ("signer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="employee_separation_signatures", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-signed_at"]},
        ),
    ]
