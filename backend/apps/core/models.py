from django.conf import settings
from django.db import models
from django.utils import timezone
import uuid
class Company(models.Model):
 class Status(models.TextChoices):
  ACTIVE="active","Ativa"
  SUSPENDED="suspended","Suspensa"
  CANCELLED="cancelled","Cancelada"
 name=models.CharField(max_length=180)
 trade_name=models.CharField(max_length=180,blank=True)
 document=models.CharField(max_length=18,unique=True)
 email=models.EmailField(blank=True)
 phone=models.CharField(max_length=30,blank=True)
 status=models.CharField(max_length=20,choices=Status.choices,default=Status.ACTIVE)
 plan_code=models.CharField(max_length=30,default="starter")
 active_employee_limit=models.PositiveIntegerField(default=100)
 created_at=models.DateTimeField(auto_now_add=True)
 def __str__(self): return self.trade_name or self.name
class CompanyMembership(models.Model):
 class Role(models.TextChoices):
  OWNER="owner","Proprietário"
  ADMIN="admin","Administrador"
  HR="hr","Recursos Humanos"
  MANAGER="manager","Gestor"
  EMPLOYEE="employee","Colaborador"
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="memberships")
 user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="company_memberships")
 role=models.CharField(max_length=20,choices=Role.choices,default=Role.EMPLOYEE)
 is_active=models.BooleanField(default=True)
 class Meta:
  constraints=[models.UniqueConstraint(fields=["company","user"],name="uniq_company_user_membership")]
class CompanyUnit(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="units")
 name=models.CharField(max_length=150)
 code=models.CharField(max_length=30,blank=True)
 is_active=models.BooleanField(default=True)
 class Meta:
  constraints=[models.UniqueConstraint(fields=["company","name"],name="uniq_unit_name_per_company")]
class Department(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="departments")
 name=models.CharField(max_length=150)
 is_active=models.BooleanField(default=True)
 class Meta:
  constraints=[models.UniqueConstraint(fields=["company","name"],name="uniq_department_name_per_company")]
class Employee(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="employees")
 unit=models.ForeignKey(CompanyUnit,on_delete=models.PROTECT,null=True,blank=True,related_name="employees")
 department=models.ForeignKey(Department,on_delete=models.PROTECT,null=True,blank=True,related_name="employees")
 employee_number=models.CharField(max_length=30)
 full_name=models.CharField(max_length=180)
 cpf=models.CharField(max_length=14,blank=True)
 email=models.EmailField(blank=True)
 job_title=models.CharField(max_length=120,blank=True)
 birth_date=models.DateField(null=True,blank=True)
 hire_date=models.DateField(null=True,blank=True)
 weekly_hours=models.DecimalField(max_digits=5,decimal_places=2,default=40)
 work_schedule=models.ForeignKey("WorkSchedule",on_delete=models.SET_NULL,null=True,blank=True,related_name="employees")
 schedule_cycle_anchor=models.DateField(null=True,blank=True,help_text="Data de referência para alternância de dias na escala 12x36.")
 work_start_time=models.TimeField(default="08:00")
 daily_work_minutes=models.PositiveSmallIntegerField(default=480)
 tolerance_minutes=models.PositiveSmallIntegerField(default=10)
 is_active=models.BooleanField(default=True)
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["full_name"]
  constraints=[models.UniqueConstraint(fields=["company","employee_number"],name="uniq_employee_number_per_company")]
 def __str__(self): return f"{self.employee_number} - {self.full_name}"


class LeaveRecord(models.Model):
 class Kind(models.TextChoices):
  VACATION="vacation","Férias"
  MEDICAL="medical_leave","Afastamento médico"
  PERSONAL="personal_leave","Afastamento pessoal"
  PARENTAL="parental_leave","Licença parental"
  OTHER="other","Outro"
 class Status(models.TextChoices):
  REQUESTED="requested","Solicitado"
  APPROVED="approved","Aprovado"
  IN_PROGRESS="in_progress","Em andamento"
  COMPLETED="completed","Concluído"
  CANCELLED="cancelled","Cancelado"
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="leave_records")
 employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="leave_records")
 kind=models.CharField(max_length=24,choices=Kind.choices,default=Kind.VACATION)
 start_date=models.DateField()
 end_date=models.DateField()
 status=models.CharField(max_length=20,choices=Status.choices,default=Status.REQUESTED)
 notes=models.TextField(blank=True)
 vacation_period=models.ForeignKey("VacationPeriod",on_delete=models.SET_NULL,null=True,blank=True,related_name="leave_records")
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["-start_date","employee__full_name"]
 def __str__(self): return f"{self.employee.full_name} - {self.get_kind_display()} ({self.start_date} a {self.end_date})"


class VacationPeriod(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="vacation_periods")
 employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="vacation_periods")
 acquisition_start=models.DateField()
 acquisition_end=models.DateField()
 entitlement_days=models.PositiveSmallIntegerField(default=30)
 notes=models.TextField(blank=True)
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["-acquisition_start","employee__full_name"]
  constraints=[models.UniqueConstraint(fields=["employee","acquisition_start"],name="uniq_vacation_period_employee_start")]
 def __str__(self): return f"{self.employee.full_name} - {self.acquisition_start} a {self.acquisition_end}"


def time_entry_photo_upload_path(instance, filename):
 extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
 if extension not in {"jpg", "jpeg", "png", "webp"}:
  extension = "jpg"
 return f"time_entry_photos/{instance.company_id}/{instance.employee_id}/{uuid.uuid4().hex}.{extension}"


class TimeEntry(models.Model):
 class EventType(models.TextChoices):
  CLOCK_IN="clock_in","Entrada"
  BREAK_START="break_start","Início do intervalo"
  BREAK_END="break_end","Fim do intervalo"
  CLOCK_OUT="clock_out","Saída"
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="time_entries")
 employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="time_entries")
 event_type=models.CharField(max_length=20,choices=EventType.choices)
 occurred_at=models.DateTimeField()
 photo=models.FileField(upload_to=time_entry_photo_upload_path,null=True,blank=True)
 notes=models.CharField(max_length=240,blank=True)
 created_at=models.DateTimeField(auto_now_add=True)
 class Meta:
  ordering=["-occurred_at","employee__full_name"]
 def __str__(self): return f"{self.employee.full_name} - {self.get_event_type_display()} - {self.occurred_at}"


class AttendanceClosure(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="attendance_closures")
 attendance_date=models.DateField()
 closed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="attendance_closures")
 closed_at=models.DateTimeField(auto_now_add=True)
 notes=models.CharField(max_length=240,blank=True)
 class Meta:
  constraints=[models.UniqueConstraint(fields=["company","attendance_date"],name="uniq_attendance_closure_company_date")]
  ordering=["-attendance_date"]


class TimeBankAdjustment(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="time_bank_adjustments")
 employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="time_bank_adjustments")
 adjustment_date=models.DateField()
 minutes=models.IntegerField(help_text="Positivo credita horas; negativo debita horas.")
 reason=models.CharField(max_length=240)
 created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="time_bank_adjustments")
 created_at=models.DateTimeField(auto_now_add=True)
 class Meta:
  ordering=["-adjustment_date","employee__full_name"]
 def __str__(self): return f"{self.employee.full_name} - {self.minutes} min - {self.adjustment_date}"


class WorkSchedule(models.Model):
 class ScheduleType(models.TextChoices):
  FIXED="fixed","Jornada fixa"
  CUSTOM="custom","Dias personalizados"
  TWELVE_THIRTY_SIX="12x36","Escala 12x36"
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="work_schedules")
 name=models.CharField(max_length=120)
 schedule_type=models.CharField(max_length=10,choices=ScheduleType.choices,default=ScheduleType.FIXED)
 start_time=models.TimeField(default="08:00")
 end_time=models.TimeField(default="17:00")
 break_minutes=models.PositiveSmallIntegerField(default=60)
 daily_work_minutes=models.PositiveSmallIntegerField(default=480)
 tolerance_minutes=models.PositiveSmallIntegerField(default=10)
 weekdays=models.JSONField(default=list,blank=True,help_text="Dias da semana: 0 segunda a 6 domingo.")
 cycle_work_days=models.PositiveSmallIntegerField(default=1)
 cycle_rest_days=models.PositiveSmallIntegerField(default=1)
 is_active=models.BooleanField(default=True)
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["name"]
  constraints=[models.UniqueConstraint(fields=["company","name"],name="uniq_work_schedule_name_per_company")]
 def __str__(self): return f"{self.name} ({self.get_schedule_type_display()})"



class EmployeeScheduleAssignment(models.Model):
 employee=models.ForeignKey(Employee,on_delete=models.CASCADE,related_name="schedule_assignments")
 schedule=models.ForeignKey(WorkSchedule,on_delete=models.SET_NULL,null=True,blank=True,related_name="employee_assignments")
 effective_from=models.DateField()
 effective_to=models.DateField(null=True,blank=True)
 cycle_anchor=models.DateField(null=True,blank=True)
 assigned_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name="schedule_assignments_made")
 created_at=models.DateTimeField(auto_now_add=True)
 class Meta:
  ordering=["-effective_from","-created_at"]
  constraints=[models.UniqueConstraint(fields=["employee","effective_from"],name="uniq_employee_schedule_start")]
 def __str__(self):
  return f"{self.employee.full_name} - {self.schedule.name if self.schedule else 'Sem escala'} desde {self.effective_from}"


class AttendanceReview(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="attendance_reviews")
 employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="attendance_reviews")
 month=models.DateField(help_text="Primeiro dia da competência conferida.")
 reviewed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="attendance_reviews")
 reviewed_at=models.DateTimeField(auto_now_add=True)
 notes=models.CharField(max_length=500,blank=True)
 class Meta:
  ordering=["-month","employee__full_name"]
  constraints=[models.UniqueConstraint(fields=["employee","month"],name="uniq_attendance_review_employee_month")]
 def __str__(self):
  return f"{self.employee.full_name} - {self.month:%Y-%m} conferido pelo RH"


class AuditEvent(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="audit_events")
 actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="audit_events")
 action=models.CharField(max_length=80)
 entity_type=models.CharField(max_length=60)
 entity_id=models.CharField(max_length=80,blank=True)
 employee=models.ForeignKey(Employee,on_delete=models.SET_NULL,null=True,blank=True,related_name="audit_events")
 description=models.CharField(max_length=240)
 metadata=models.JSONField(default=dict,blank=True)
 ip_address=models.GenericIPAddressField(null=True,blank=True)
 user_agent=models.CharField(max_length=500,blank=True)
 created_at=models.DateTimeField(auto_now_add=True)
 class Meta:
  ordering=["-created_at","-id"]
 def __str__(self):
  return f"{self.company.name} - {self.description} - {self.created_at}"


class HRNotification(models.Model):
 company=models.ForeignKey(Company,on_delete=models.CASCADE,related_name="hr_notifications")
 employee=models.ForeignKey(Employee,on_delete=models.SET_NULL,null=True,blank=True,related_name="hr_notifications")
 category=models.CharField(max_length=40)
 unique_key=models.CharField(max_length=180)
 title=models.CharField(max_length=180)
 message=models.CharField(max_length=500)
 target_date=models.DateField(null=True,blank=True)
 is_read=models.BooleanField(default=False)
 is_active=models.BooleanField(default=True)
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["is_read","target_date","-created_at"]
  constraints=[models.UniqueConstraint(fields=["company","unique_key"],name="uniq_hr_notification_company_key")]
  indexes=[models.Index(fields=["company","is_active","is_read"],name="core_hrnot_company_7a81d2_idx")]
 def __str__(self): return f"{self.title} - {self.company.name}"


import uuid

def employee_document_upload_path(instance, filename):
 extension=filename.rsplit(".",1)[-1].lower() if "." in filename else "bin"
 owner_id = instance.employee_id or ("admissions-" + str(instance.admission_id or "unassigned"))
 return f"company_documents/{instance.company_id}/{owner_id}/{uuid.uuid4().hex}.{extension}"

class EmployeeDocument(models.Model):
 class Category(models.TextChoices):
  IDENTITY="identity","Identificação"
  ADDRESS="address","Comprovante de endereço"
  CONTRACT="contract","Contrato e admissão"
  EDUCATION="education","Formação e certificados"
  BENEFIT="benefit","Benefícios"
  OCCUPATIONAL="occupational","Saúde ocupacional"
  TERMINATION="termination","Rescisão e desligamento"
  OTHER="other","Outros"
 company=models.ForeignKey(Company,on_delete=models.CASCADE,related_name="employee_documents")
 employee=models.ForeignKey(Employee,on_delete=models.CASCADE,null=True,blank=True,related_name="documents")
 admission=models.ForeignKey("EmployeeAdmission",on_delete=models.CASCADE,null=True,blank=True,related_name="documents")
 separation=models.ForeignKey("EmployeeSeparation",on_delete=models.CASCADE,null=True,blank=True,related_name="documents")
 training=models.ForeignKey("EmployeeTraining",on_delete=models.CASCADE,null=True,blank=True,related_name="certificate_documents")
 category=models.CharField(max_length=24,choices=Category.choices,default=Category.OTHER)
 title=models.CharField(max_length=180)
 description=models.CharField(max_length=500,blank=True)
 issued_at=models.DateField(null=True,blank=True)
 expires_at=models.DateField(null=True,blank=True)
 file=models.FileField(upload_to=employee_document_upload_path)
 original_filename=models.CharField(max_length=255)
 content_type=models.CharField(max_length=120,blank=True)
 file_size=models.PositiveIntegerField(default=0)
 uploaded_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="uploaded_employee_documents")
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["employee__full_name","category","title"]
  indexes=[models.Index(fields=["company","employee","expires_at"],name="core_empdoc_company_exp_idx")]
 def __str__(self):
  owner=self.employee.full_name if self.employee_id else self.admission.full_name if self.admission_id else "Documento sem vínculo"
  return f"{owner} - {self.title}"


class EmployeeAdmission(models.Model):
 class Status(models.TextChoices):
  DRAFT="draft","Em preparação"
  PENDING="pending_documents","Documentos pendentes"
  READY="ready","Pronta para concluir"
  COMPLETED="completed","Admissão concluída"
  CANCELLED="cancelled","Cancelada"
 company=models.ForeignKey(Company,on_delete=models.CASCADE,related_name="employee_admissions")
 full_name=models.CharField(max_length=180)
 cpf=models.CharField(max_length=14,blank=True)
 email=models.EmailField(blank=True)
 phone=models.CharField(max_length=30,blank=True)
 employee_number=models.CharField(max_length=30,blank=True)
 job_title=models.CharField(max_length=120,blank=True)
 department=models.ForeignKey(Department,on_delete=models.SET_NULL,null=True,blank=True,related_name="admissions")
 unit=models.ForeignKey(CompanyUnit,on_delete=models.SET_NULL,null=True,blank=True,related_name="admissions")
 birth_date=models.DateField(null=True,blank=True)
 planned_hire_date=models.DateField(null=True,blank=True)
 weekly_hours=models.DecimalField(max_digits=5,decimal_places=2,default=40)
 required_documents=models.JSONField(default=list,blank=True)
 notes=models.TextField(blank=True)
 status=models.CharField(max_length=24,choices=Status.choices,default=Status.DRAFT)
 employee=models.OneToOneField(Employee,on_delete=models.SET_NULL,null=True,blank=True,related_name="admission")
 created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="employee_admissions_created")
 completed_at=models.DateTimeField(null=True,blank=True)
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["-created_at"]
 def __str__(self): return f"{self.full_name} - {self.get_status_display()}"


class EmployeeSeparation(models.Model):
 class Reason(models.TextChoices):
  RESIGNATION="resignation","Pedido de demissão"
  DISMISSAL_WITHOUT_CAUSE="dismissal_without_cause","Dispensa sem justa causa"
  DISMISSAL_WITH_CAUSE="dismissal_with_cause","Dispensa por justa causa"
  AGREEMENT="agreement","Acordo entre as partes"
  END_OF_CONTRACT="end_of_contract","Término de contrato"
  OTHER="other","Outro"
 class Status(models.TextChoices):
  DRAFT="draft","Em preparação"
  PENDING="pending","Pendente"
  IN_REVIEW="in_review","Em conferência"
  COMPLETED="completed","Concluído"
  CANCELLED="cancelled","Cancelado"
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="separations")
 employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="separations")
 reason=models.CharField(max_length=32,choices=Reason.choices,default=Reason.OTHER)
 request_date=models.DateField(default=timezone.now)
 planned_last_working_day=models.DateField(null=True,blank=True)
 termination_date=models.DateField(null=True,blank=True)
 status=models.CharField(max_length=20,choices=Status.choices,default=Status.DRAFT)
 notes=models.TextField(blank=True)
 checklist=models.JSONField(default=list,blank=True)
 homologation_checklist=models.JSONField(default=list,blank=True)
 approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name="employee_separations_approved")
 approved_at=models.DateTimeField(null=True,blank=True)
 approval_notes=models.CharField(max_length=500,blank=True)
 responsible=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="employee_separations")
 completed_at=models.DateTimeField(null=True,blank=True)
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["-created_at"]
  indexes=[models.Index(fields=["company","status"],name="core_sep_company_status_idx")]
 def __str__(self): return f"{self.employee.full_name} - {self.get_status_display()}"


class EmployeeSeparationSignature(models.Model):
 separation=models.OneToOneField(EmployeeSeparation,on_delete=models.PROTECT,related_name="electronic_signature")
 signer=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="employee_separation_signatures")
 signer_name=models.CharField(max_length=180)
 signer_role=models.CharField(max_length=32)
 signed_at=models.DateTimeField(auto_now_add=True)
 report_hash=models.CharField(max_length=64)
 signature_method=models.CharField(max_length=40,default="authenticated_account")
 class Meta:
  ordering=["-signed_at"]
 def __str__(self): return f"Assinatura de {self.signer_name} - desligamento #{self.separation_id}"


class EmployeeTraining(models.Model):
 class TrainingType(models.TextChoices):
  INTERNAL="internal","Interno"
  EXTERNAL="external","Externo"
  MANDATORY="mandatory","Obrigatório"
 class Status(models.TextChoices):
  PLANNED="planned","Planejado"
  IN_PROGRESS="in_progress","Em andamento"
  COMPLETED="completed","Concluído"
  CANCELLED="cancelled","Cancelado"
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="employee_trainings")
 employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="trainings")
 course_name=models.CharField(max_length=180)
 provider=models.CharField(max_length=180,blank=True)
 training_type=models.CharField(max_length=16,choices=TrainingType.choices,default=TrainingType.INTERNAL)
 start_date=models.DateField()
 end_date=models.DateField(null=True,blank=True)
 workload_hours=models.DecimalField(max_digits=7,decimal_places=2,default=0)
 status=models.CharField(max_length=16,choices=Status.choices,default=Status.PLANNED)
 notes=models.CharField(max_length=1000,blank=True)
 created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="employee_trainings_created")
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["-start_date","employee__full_name"]
  indexes=[models.Index(fields=["company","status","start_date"],name="core_trn_co_st_idx")]
 def __str__(self): return f"{self.course_name} - {self.employee.full_name}"


class EmployeeTrainingRequirement(models.Model):
 company=models.ForeignKey(Company,on_delete=models.CASCADE,related_name="training_requirements")
 course_name=models.CharField(max_length=180)
 department=models.ForeignKey(Department,on_delete=models.CASCADE,null=True,blank=True,related_name="training_requirements")
 job_title=models.CharField(max_length=120,blank=True,help_text="Vazio aplica a todos os cargos do escopo.")
 workload_hours=models.DecimalField(max_digits=7,decimal_places=2,default=0)
 validity_months=models.PositiveSmallIntegerField(null=True,blank=True,help_text="Vazio significa validade sem prazo.")
 due_soon_days=models.PositiveSmallIntegerField(default=30)
 is_active=models.BooleanField(default=True)
 notes=models.CharField(max_length=500,blank=True)
 created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="training_requirements_created")
 created_at=models.DateTimeField(auto_now_add=True)
 updated_at=models.DateTimeField(auto_now=True)
 class Meta:
  ordering=["course_name","department__name","job_title"]
  indexes=[models.Index(fields=["company","is_active"],name="core_trreq_company_active_idx")]
 def __str__(self): return f"{self.course_name} - {self.company.name}"
