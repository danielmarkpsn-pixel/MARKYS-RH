import django.db.models.deletion
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[
  ("core","0008_employee_schedule_assignment"),
 ]
 operations=[
  migrations.CreateModel(
   name="VacationPeriod",
   fields=[
    ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
    ("acquisition_start",models.DateField()),
    ("acquisition_end",models.DateField()),
    ("entitlement_days",models.PositiveSmallIntegerField(default=30)),
    ("notes",models.TextField(blank=True)),
    ("created_at",models.DateTimeField(auto_now_add=True)),
    ("updated_at",models.DateTimeField(auto_now=True)),
    ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="vacation_periods",to="core.company")),
    ("employee",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="vacation_periods",to="core.employee")),
   ],
   options={"ordering":["-acquisition_start","employee__full_name"]},
  ),
  migrations.AddField(
   model_name="leaverecord",
   name="vacation_period",
   field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="leave_records",to="core.vacationperiod"),
  ),
  migrations.AddConstraint(
   model_name="vacationperiod",
   constraint=models.UniqueConstraint(fields=("employee","acquisition_start"),name="uniq_vacation_period_employee_start"),
  ),
 ]
