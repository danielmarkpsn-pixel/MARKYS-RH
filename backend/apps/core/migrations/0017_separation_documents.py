import django.db.models.deletion
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[("core","0016_employee_separation")]
 operations=[
  migrations.AddField(model_name="employeedocument",name="separation",field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.CASCADE,related_name="documents",to="core.employeeseparation")),
  migrations.AlterField(model_name="employeedocument",name="category",field=models.CharField(choices=[("identity","Identificação"),("address","Comprovante de endereço"),("contract","Contrato e admissão"),("education","Formação e certificados"),("benefit","Benefícios"),("occupational","Saúde ocupacional"),("termination","Rescisão e desligamento"),("other","Outros")],default="other",max_length=24)),
 ]
