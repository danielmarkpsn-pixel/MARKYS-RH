import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models


class Migration(migrations.Migration):
 dependencies=[("core","0005_attendance_closure"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
 operations=[
  migrations.CreateModel(name="TimeBankAdjustment",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("adjustment_date",models.DateField()),
   ("minutes",models.IntegerField(help_text="Positivo credita horas; negativo debita horas.")),
   ("reason",models.CharField(max_length=240)),
   ("created_at",models.DateTimeField(auto_now_add=True)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="time_bank_adjustments",to="core.company")),
   ("employee",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="time_bank_adjustments",to="core.employee")),
   ("created_by",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="time_bank_adjustments",to=settings.AUTH_USER_MODEL)),
  ],options={"ordering":["-adjustment_date","employee__full_name"]}),
 ]
