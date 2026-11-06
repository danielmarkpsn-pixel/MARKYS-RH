import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models

class Migration(migrations.Migration):
 initial=True
 dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
 operations=[
  migrations.CreateModel(name="Company",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("name",models.CharField(max_length=180)),
   ("trade_name",models.CharField(blank=True,max_length=180)),
   ("document",models.CharField(max_length=18,unique=True)),
   ("email",models.EmailField(blank=True,max_length=254)),
   ("phone",models.CharField(blank=True,max_length=30)),
   ("status",models.CharField(choices=[("active","Ativa"),("suspended","Suspensa"),("cancelled","Cancelada")],default="active",max_length=20)),
   ("plan_code",models.CharField(default="starter",max_length=30)),
   ("active_employee_limit",models.PositiveIntegerField(default=100)),
   ("created_at",models.DateTimeField(auto_now_add=True)),
  ]),
  migrations.CreateModel(name="CompanyUnit",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("name",models.CharField(max_length=150)),("code",models.CharField(blank=True,max_length=30)),
   ("is_active",models.BooleanField(default=True)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="units",to="core.company")),
  ]),
  migrations.CreateModel(name="Department",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("name",models.CharField(max_length=150)),("is_active",models.BooleanField(default=True)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="departments",to="core.company")),
  ]),
  migrations.CreateModel(name="CompanyMembership",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("role",models.CharField(choices=[("owner","Proprietário"),("admin","Administrador"),("hr","Recursos Humanos"),("manager","Gestor"),("employee","Colaborador")],default="employee",max_length=20)),
   ("is_active",models.BooleanField(default=True)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="memberships",to="core.company")),
   ("user",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="company_memberships",to=settings.AUTH_USER_MODEL)),
  ]),
  migrations.AddConstraint(model_name="companyunit",constraint=models.UniqueConstraint(fields=("company","name"),name="uniq_unit_name_per_company")),
  migrations.AddConstraint(model_name="department",constraint=models.UniqueConstraint(fields=("company","name"),name="uniq_department_name_per_company")),
  migrations.AddConstraint(model_name="companymembership",constraint=models.UniqueConstraint(fields=("company","user"),name="uniq_company_user_membership")),
 ]
