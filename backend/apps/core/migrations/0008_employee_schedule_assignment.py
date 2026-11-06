import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[
  ("core","0007_work_schedule"),
  migrations.swappable_dependency(settings.AUTH_USER_MODEL),
 ]
 operations=[
  migrations.CreateModel(name="EmployeeScheduleAssignment",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("effective_from",models.DateField()),
   ("effective_to",models.DateField(blank=True,null=True)),
   ("cycle_anchor",models.DateField(blank=True,null=True)),
   ("created_at",models.DateTimeField(auto_now_add=True)),
   ("assigned_by",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="schedule_assignments_made",to=settings.AUTH_USER_MODEL)),
   ("employee",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="schedule_assignments",to="core.employee")),
   ("schedule",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="employee_assignments",to="core.workschedule")),
  ],options={"ordering":["-effective_from","-created_at"]}),
  migrations.AddConstraint(model_name="employeescheduleassignment",constraint=models.UniqueConstraint(fields=("employee","effective_from"),name="uniq_employee_schedule_start")),
 ]
