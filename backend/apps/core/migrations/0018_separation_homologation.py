import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[("core","0017_separation_documents"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
 operations=[
  migrations.AddField(model_name="employeeseparation",name="homologation_checklist",field=models.JSONField(blank=True,default=list)),
  migrations.AddField(model_name="employeeseparation",name="approved_by",field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.PROTECT,related_name="employee_separations_approved",to=settings.AUTH_USER_MODEL)),
  migrations.AddField(model_name="employeeseparation",name="approved_at",field=models.DateTimeField(blank=True,null=True)),
  migrations.AddField(model_name="employeeseparation",name="approval_notes",field=models.CharField(blank=True,max_length=500)),
 ]
