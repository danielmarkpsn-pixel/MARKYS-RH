import django.db.models.deletion
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[("core","0002_employee")]
 operations=[
  migrations.CreateModel(name="LeaveRecord",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("kind",models.CharField(choices=[("vacation","Férias"),("medical_leave","Afastamento médico"),("personal_leave","Afastamento pessoal"),("parental_leave","Licença parental"),("other","Outro")],default="vacation",max_length=24)),
   ("start_date",models.DateField()),
   ("end_date",models.DateField()),
   ("status",models.CharField(choices=[("requested","Solicitado"),("approved","Aprovado"),("in_progress","Em andamento"),("completed","Concluído"),("cancelled","Cancelado")],default="requested",max_length=20)),
   ("notes",models.TextField(blank=True)),
   ("created_at",models.DateTimeField(auto_now_add=True)),
   ("updated_at",models.DateTimeField(auto_now=True)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="leave_records",to="core.company")),
   ("employee",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="leave_records",to="core.employee")),
  ],options={"ordering":["-start_date","employee__full_name"]}),
 ]
