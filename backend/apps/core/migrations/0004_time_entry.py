import django.db.models.deletion
from django.db import migrations,models


class Migration(migrations.Migration):
 dependencies=[("core","0003_leave_record")]
 operations=[
  migrations.CreateModel(name="TimeEntry",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("event_type",models.CharField(choices=[("clock_in","Entrada"),("break_start","Início do intervalo"),("break_end","Fim do intervalo"),("clock_out","Saída")],max_length=20)),
   ("occurred_at",models.DateTimeField()),
   ("notes",models.CharField(blank=True,max_length=240)),
   ("created_at",models.DateTimeField(auto_now_add=True)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="time_entries",to="core.company")),
   ("employee",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="time_entries",to="core.employee")),
  ],options={"ordering":["-occurred_at","employee__full_name"]}),
 ]
