import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Company', fields=[
            ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)),
            ('name', models.CharField(max_length=180)), ('legal_name', models.CharField(blank=True, max_length=220)),
            ('tax_id', models.CharField(blank=True, db_index=True, max_length=18)),
            ('status', models.CharField(choices=[('active', 'Ativa'), ('suspended', 'Suspensa'), ('canceled', 'Cancelada')], default='active', max_length=16)),
            ('plan_code', models.CharField(default='starter', max_length=30)), ('active_employee_limit', models.PositiveIntegerField(default=100)),
        ], options={'ordering': ['name'], 'verbose_name': 'empresa', 'verbose_name_plural': 'empresas'}),
        migrations.CreateModel(name='Department', fields=[
            ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)),
            ('name', models.CharField(max_length=150)), ('description', models.TextField(blank=True)), ('is_active', models.BooleanField(default=True)),
            ('company', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='departments', to='core.company')),
        ], options={'ordering': ['name']}),
        migrations.CreateModel(name='CompanyUnit', fields=[
            ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)),
            ('name', models.CharField(max_length=150)), ('code', models.CharField(blank=True, max_length=30)), ('is_active', models.BooleanField(default=True)),
            ('company', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='units', to='core.company')),
        ], options={'ordering': ['name']}),
        migrations.CreateModel(name='Membership', fields=[
            ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)),
            ('role', models.CharField(choices=[('owner', 'Proprietário'), ('admin', 'Administrador'), ('hr', 'Recursos Humanos'), ('manager', 'Gestor'), ('employee', 'Colaborador')], default='employee', max_length=16)),
            ('is_active', models.BooleanField(default=True)),
            ('company', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='memberships', to='core.company')),
            ('user', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='company_memberships', to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.AddConstraint(model_name='department', constraint=models.UniqueConstraint(fields=('company', 'name'), name='unique_department_name_per_company')),
        migrations.AddConstraint(model_name='companyunit', constraint=models.UniqueConstraint(fields=('company', 'name'), name='unique_unit_name_per_company')),
        migrations.AddConstraint(model_name='membership', constraint=models.UniqueConstraint(fields=('user', 'company'), name='unique_user_company_membership')),
        migrations.AddIndex(model_name='membership', index=models.Index(fields=['company', 'is_active'], name='core_member_company_7a')),
    ]
