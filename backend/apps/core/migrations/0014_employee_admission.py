import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[("core","0013_employee_document"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
 operations=[
  migrations.CreateModel(name="EmployeeAdmission",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("full_name",models.CharField(max_length=180)),("cpf",models.CharField(blank=True,max_length=14)),
   ("email",models.EmailField(blank=True,max_length=254)),("phone",models.CharField(blank=True,max_length=30)),
   ("employee_number",models.CharField(blank=True,max_length=30)),("job_title",models.CharField(blank=True,max_length=120)),
   ("birth_date",models.DateField(blank=True,null=True)),("planned_hire_date",models.DateField(blank=True,null=True)),
   ("weekly_hours",models.DecimalField(decimal_places=2,default=40,max_digits=5)),
   ("required_documents",models.JSONField(blank=True,default=list)),("notes",models.TextField(blank=True)),
   ("status",models.CharField(choices=[("draft","Em preparação"),("pending_documents","Documentos pendentes"),("ready","Pronta para concluir"),("completed","Admissão concluída"),("cancelled","Cancelada")],default="draft",max_length=24)),
   ("completed_at",models.DateTimeField(blank=True,null=True)),("created_at",models.DateTimeField(auto_now_add=True)),("updated_at",models.DateTimeField(auto_now=True)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="employee_admissions",to="core.company")),
   ("created_by",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="employee_admissions_created",to=settings.AUTH_USER_MODEL)),
   ("department",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="admissions",to="core.department")),
   ("employee",models.OneToOneField(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="admission",to="core.employee")),
   ("unit",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="admissions",to="core.companyunit")),
  ],options={"ordering":["-created_at"]})
 ]
