import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[
  ("core","0009_vacation_period"),
  migrations.swappable_dependency(settings.AUTH_USER_MODEL),
 ]
 operations=[
  migrations.CreateModel(
   name="AttendanceReview",
   fields=[
    ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
    ("month",models.DateField(help_text="Primeiro dia da competência conferida.")),
    ("reviewed_at",models.DateTimeField(auto_now_add=True)),
    ("notes",models.CharField(blank=True,max_length=500)),
    ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="attendance_reviews",to="core.company")),
    ("employee",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="attendance_reviews",to="core.employee")),
    ("reviewed_by",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="attendance_reviews",to=settings.AUTH_USER_MODEL)),
   ],
   options={"ordering":["-month","employee__full_name"]},
  ),
  migrations.AddConstraint(
   model_name="attendancereview",
   constraint=models.UniqueConstraint(fields=("employee","month"),name="uniq_attendance_review_employee_month"),
  ),
 ]
