import django.db.models.deletion
from django.db import migrations,models


class Migration(migrations.Migration):
 dependencies=[("core","0006_time_bank_adjustment")]
 operations=[
  migrations.CreateModel(name="WorkSchedule",fields=[
   ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
   ("name",models.CharField(max_length=120)),
   ("schedule_type",models.CharField(choices=[("fixed","Jornada fixa"),("custom","Dias personalizados"),("12x36","Escala 12x36")],default="fixed",max_length=10)),
   ("start_time",models.TimeField(default="08:00")),
   ("end_time",models.TimeField(default="17:00")),
   ("break_minutes",models.PositiveSmallIntegerField(default=60)),
   ("daily_work_minutes",models.PositiveSmallIntegerField(default=480)),
   ("tolerance_minutes",models.PositiveSmallIntegerField(default=10)),
   ("weekdays",models.JSONField(blank=True,default=list,help_text="Dias da semana: 0 segunda a 6 domingo.")),
   ("cycle_work_days",models.PositiveSmallIntegerField(default=1)),
   ("cycle_rest_days",models.PositiveSmallIntegerField(default=1)),
   ("is_active",models.BooleanField(default=True)),
   ("created_at",models.DateTimeField(auto_now_add=True)),
   ("updated_at",models.DateTimeField(auto_now=True)),
   ("company",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="work_schedules",to="core.company")),
  ],options={"ordering":["name"]}),
  migrations.AddConstraint(model_name="workschedule",constraint=models.UniqueConstraint(fields=("company","name"),name="uniq_work_schedule_name_per_company")),
  migrations.AddField(model_name="employee",name="work_schedule",field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="employees",to="core.workschedule")),
  migrations.AddField(model_name="employee",name="schedule_cycle_anchor",field=models.DateField(blank=True,help_text="Data de referência para alternância de dias na escala 12x36.",null=True)),
 ]
