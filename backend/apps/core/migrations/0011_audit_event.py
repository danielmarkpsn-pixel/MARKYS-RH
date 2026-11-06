import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models

class Migration(migrations.Migration):
 dependencies=[
  ("core","0010_attendance_review"),
  migrations.swappable_dependency(settings.AUTH_USER_MODEL),
 ]
 operations=[
  migrations.CreateModel(
   name="AuditEvent",
   fields=[
    ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
    ("action",models.CharField(max_length=80)),
    ("entity_type",models.CharField(max_length=60)),
    ("entity_id",models.CharField(blank=True,max_length=80)),
    ("description",models.CharField(max_length=240)),
    ("metadata",models.JSONField(blank=True,default=dict)),
    ("ip_address",models.GenericIPAddressField(blank=True,null=True)),
    ("user_agent",models.CharField(blank=True,max_length=500)),
    ("created_at",models.DateTimeField(auto_now_add=True)),
    ("actor",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="audit_events",to=settings.AUTH_USER_MODEL)),
    ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="audit_events",to="core.company")),
    ("employee",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="audit_events",to="core.employee")),
   ],
   options={"ordering":["-created_at","-id"]},
  ),
  migrations.AddIndex(model_name="auditevent",index=models.Index(fields=["company","-created_at"],name="core_auditev_company_5f77d9_idx")),
  migrations.AddIndex(model_name="auditevent",index=models.Index(fields=["company","action"],name="core_auditev_company_6c0f2b_idx")),
 ]
