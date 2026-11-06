import django.db.models.deletion
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[("core","0001_initial")]
 operations=[
  migrations.CreateModel(name="Employee",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("employee_number",models.CharField(max_length=30)),
   ("full_name",models.CharField(max_length=180)),
   ("email",models.EmailField(blank=True,max_length=254)),
   ("job_title",models.CharField(blank=True,max_length=120)),
   ("birth_date",models.DateField(blank=True,null=True)),
   ("hire_date",models.DateField(blank=True,null=True)),
   ("weekly_hours",models.DecimalField(decimal_places=2,default=40,max_digits=5)),
   ("is_active",models.BooleanField(default=True)),
   ("created_at",models.DateTimeField(auto_now_add=True)),
   ("updated_at",models.DateTimeField(auto_now=True)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="employees",to="core.company")),
   ("department",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.PROTECT,related_name="employees",to="core.department")),
   ("unit",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.PROTECT,related_name="employees",to="core.companyunit")),
  ],options={"ordering":["full_name"]}),
  migrations.AddConstraint(model_name="employee",constraint=models.UniqueConstraint(fields=("company","employee_number"),name="uniq_employee_number_per_company")),
 ]
