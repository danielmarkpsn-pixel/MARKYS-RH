import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models


class Migration(migrations.Migration):
 dependencies=[("core","0004_time_entry"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
 operations=[
  migrations.AddField(model_name="employee",name="work_start_time",field=models.TimeField(default="08:00")),
  migrations.AddField(model_name="employee",name="daily_work_minutes",field=models.PositiveSmallIntegerField(default=480)),
  migrations.AddField(model_name="employee",name="tolerance_minutes",field=models.PositiveSmallIntegerField(default=10)),
  migrations.CreateModel(name="AttendanceClosure",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("attendance_date",models.DateField()),
   ("closed_at",models.DateTimeField(auto_now_add=True)),
   ("notes",models.CharField(blank=True,max_length=240)),
   ("closed_by",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="attendance_closures",to=settings.AUTH_USER_MODEL)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="attendance_closures",to="core.company")),
  ],options={"ordering":["-attendance_date"]}),
  migrations.AddConstraint(model_name="attendanceclosure",constraint=models.UniqueConstraint(fields=("company","attendance_date"),name="uniq_attendance_closure_company_date")),
 ]
