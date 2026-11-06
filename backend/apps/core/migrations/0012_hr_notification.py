import django.db.models.deletion
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[("core","0011_audit_event")]
 operations=[
  migrations.CreateModel(
   name="HRNotification",
   fields=[
    ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
    ("category",models.CharField(max_length=40)),
    ("unique_key",models.CharField(max_length=180)),
    ("title",models.CharField(max_length=180)),
    ("message",models.CharField(max_length=500)),
    ("target_date",models.DateField(blank=True,null=True)),
    ("is_read",models.BooleanField(default=False)),
    ("is_active",models.BooleanField(default=True)),
    ("created_at",models.DateTimeField(auto_now_add=True)),
    ("updated_at",models.DateTimeField(auto_now=True)),
    ("company",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="hr_notifications",to="core.company")),
    ("employee",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="hr_notifications",to="core.employee")),
   ],
   options={"ordering":["is_read","target_date","-created_at"]},
  ),
  migrations.AddConstraint(model_name="hrnotification",constraint=models.UniqueConstraint(fields=("company","unique_key"),name="uniq_hr_notification_company_key")),
  migrations.AddIndex(model_name="hrnotification",index=models.Index(fields=["company","is_active","is_read"],name="core_hrnot_company_7a81d2_idx")),
 ]
