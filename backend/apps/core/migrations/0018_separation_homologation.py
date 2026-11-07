from django.db import migrations,models
import django.db.models.deletion

class Migration(migrations.Migration):
 dependencies=[("core","0017_separation_documents"),("auth","0012_alter_user_first_name_max_length")]
 operations=[
  migrations.AddField(model_name="employeeseparation",name="homologation_checklist",field=models.JSONField(blank=True,default=list)),
  migrations.AddField(model_name="employeeseparation",name="homologation_approved_at",field=models.DateTimeField(blank=True,null=True)),
  migrations.AddField(model_name="employeeseparation",name="homologation_approved_by",field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.PROTECT,related_name="employee_separations_homologated",to="auth.user")),
 ]
