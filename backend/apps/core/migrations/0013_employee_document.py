import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models
import apps.core.models

class Migration(migrations.Migration):
 dependencies=[("core","0012_hr_notification"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
 operations=[
  migrations.CreateModel(
   name="EmployeeDocument",
   fields=[
    ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
    ("category",models.CharField(choices=[("identity","Identificação"),("contract","Contrato e admissão"),("education","Formação e certificados"),("benefit","Benefícios"),("occupational","Saúde ocupacional"),("other","Outros")],default="other",max_length=24)),
    ("title",models.CharField(max_length=180)),
    ("description",models.CharField(blank=True,max_length=500)),
    ("issued_at",models.DateField(blank=True,null=True)),
    ("expires_at",models.DateField(blank=True,null=True)),
    ("file",models.FileField(upload_to=apps.core.models.employee_document_upload_path)),
    ("original_filename",models.CharField(max_length=255)),
    ("content_type",models.CharField(blank=True,max_length=120)),
    ("file_size",models.PositiveIntegerField(default=0)),
    ("created_at",models.DateTimeField(auto_now_add=True)),
    ("updated_at",models.DateTimeField(auto_now=True)),
    ("company",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="employee_documents",to="core.company")),
    ("employee",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="documents",to="core.employee")),
    ("uploaded_by",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="uploaded_employee_documents",to=settings.AUTH_USER_MODEL)),
   ],
   options={"ordering":["employee__full_name","category","title"]},
  ),
  migrations.AddIndex(model_name="employeedocument",index=models.Index(fields=["company","employee","expires_at"],name="core_empdoc_company_exp_idx")),
 ]
