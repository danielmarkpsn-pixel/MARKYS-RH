from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from .validators import only_digits,is_valid_cpf,is_valid_cpf_or_cnpj,mask_cpf
from .models import Company,CompanyMembership,CompanyUnit,Department,Employee,LeaveRecord,TimeEntry,TimeBankAdjustment,WorkSchedule,EmployeeScheduleAssignment,VacationPeriod,EmployeeDocument,EmployeeAdmission,EmployeeSeparation,EmployeeTraining,EmployeeTrainingRequirement

User=get_user_model()

class MembershipSerializer(serializers.ModelSerializer):
 company_name=serializers.CharField(source="company.name",read_only=True)
 class Meta:
  model=CompanyMembership
  fields=["id","company","company_name","role","is_active"]

def validate_unique_name_in_company(serializer,model,value,label):
 """Impede nomes duplicados (sem diferenciar maiúsculas) dentro da mesma empresa, evitando erro 500 no banco."""
 value=value.strip()
 company_id=serializer.context.get("company_id")
 if company_id is not None:
  duplicates=model.objects.filter(company_id=company_id,name__iexact=value)
  if serializer.instance: duplicates=duplicates.exclude(pk=serializer.instance.pk)
  if duplicates.exists():
   raise serializers.ValidationError(f"Já existe {label} com este nome.")
 return value

class CompanyUnitSerializer(serializers.ModelSerializer):
 employee_count=serializers.SerializerMethodField()
 class Meta:
  model=CompanyUnit
  fields=["id","name","code","is_active","employee_count"]
  read_only_fields=["id","employee_count"]
 def get_employee_count(self,obj):
  annotated=getattr(obj,"active_employee_total",None)
  return annotated if annotated is not None else obj.employees.filter(is_active=True).count()
 def validate_name(self,value):
  return validate_unique_name_in_company(self,CompanyUnit,value,"uma unidade")
 def validate(self,attrs):
  if self.instance and attrs.get("is_active") is False and self.instance.is_active:
   active=self.instance.employees.filter(is_active=True).count()
   if active:
    raise serializers.ValidationError({"is_active":f"Não é possível inativar a unidade: há {active} colaborador(es) ativo(s) vinculado(s). Transfira-os antes."})
  return attrs

class DepartmentSerializer(serializers.ModelSerializer):
 employee_count=serializers.SerializerMethodField()
 class Meta:
  model=Department
  fields=["id","name","is_active","employee_count"]
  read_only_fields=["id","employee_count"]
 def get_employee_count(self,obj):
  annotated=getattr(obj,"active_employee_total",None)
  return annotated if annotated is not None else obj.employees.filter(is_active=True).count()
 def validate_name(self,value):
  return validate_unique_name_in_company(self,Department,value,"um departamento")
 def validate(self,attrs):
  if self.instance and attrs.get("is_active") is False and self.instance.is_active:
   active=self.instance.employees.filter(is_active=True).count()
   if active:
    raise serializers.ValidationError({"is_active":f"Não é possível inativar o departamento: há {active} colaborador(es) ativo(s) vinculado(s). Transfira-os antes."})
  return attrs

class EmployeeSerializer(serializers.ModelSerializer):
 company=serializers.IntegerField(source="company_id",read_only=True)
 unit_name=serializers.CharField(source="unit.name",read_only=True)
 department_name=serializers.CharField(source="department.name",read_only=True)
 class Meta:
  model=Employee
  fields=["id","company","unit","unit_name","department","department_name","employee_number","full_name","cpf","email","job_title","birth_date","hire_date","weekly_hours","work_start_time","daily_work_minutes","tolerance_minutes","work_schedule","schedule_cycle_anchor","is_active","created_at","updated_at"]
  read_only_fields=["id","company","created_at","updated_at"]
 def to_representation(self,instance):
  data=super().to_representation(instance)
  # LGPD: o CPF completo só é exibido a perfis de RH; os demais recebem o valor mascarado.
  if not self.context.get("can_view_cpf",False):
   data["cpf"]=mask_cpf(data.get("cpf"))
  return data
 def validate(self,attrs):
  company_id=self.context.get("company_id")
  unit=attrs.get("unit",getattr(self.instance,"unit",None))
  department=attrs.get("department",getattr(self.instance,"department",None))
  work_schedule=attrs.get("work_schedule",getattr(self.instance,"work_schedule",None))
  if unit and unit.company_id!=company_id:
   raise serializers.ValidationError({"unit":"A unidade não pertence a esta empresa."})
  if department and department.company_id!=company_id:
   raise serializers.ValidationError({"department":"O departamento não pertence a esta empresa."})
  if work_schedule and work_schedule.company_id!=company_id:
   raise serializers.ValidationError({"work_schedule":"A escala não pertence a esta empresa."})
  number=attrs.get("employee_number")
  if number is not None:
   number=number.strip()
   attrs["employee_number"]=number
   duplicated_number=Employee.objects.filter(company_id=company_id,employee_number=number)
   if self.instance: duplicated_number=duplicated_number.exclude(pk=self.instance.pk)
   if duplicated_number.exists():
    raise serializers.ValidationError({"employee_number":"Já existe colaborador com esta matrícula nesta empresa."})
  cpf=attrs.get("cpf")
  if cpf:
   digits=only_digits(cpf)
   if not is_valid_cpf(digits):
    raise serializers.ValidationError({"cpf":"Informe um CPF válido."})
   duplicates=Employee.objects.filter(company_id=company_id,cpf=digits)
   if self.instance: duplicates=duplicates.exclude(pk=self.instance.pk)
   if duplicates.exists():
    raise serializers.ValidationError({"cpf":"Já existe colaborador com este CPF nesta empresa."})
   attrs["cpf"]=digits
  if work_schedule and work_schedule.schedule_type=="12x36":
   anchor=attrs.get("schedule_cycle_anchor",getattr(self.instance,"schedule_cycle_anchor",None))
   hire_date=attrs.get("hire_date",getattr(self.instance,"hire_date",None))
   if not anchor and hire_date:
    attrs["schedule_cycle_anchor"]=hire_date
   elif not anchor:
    raise serializers.ValidationError({"hire_date":"Informe a data de admissão para iniciar automaticamente a escala 12x36."})
  return attrs

class CompanyRegistrationSerializer(serializers.Serializer):
 company_name=serializers.CharField(max_length=180)
 document=serializers.CharField(max_length=18)
 owner_name=serializers.CharField(max_length=180)
 email=serializers.EmailField()
 password=serializers.CharField(write_only=True,min_length=8,trim_whitespace=False)
 password_confirm=serializers.CharField(write_only=True,trim_whitespace=False)
 def validate_document(self,value):
  normalized="".join(c for c in value if c.isdigit())
  if len(normalized) not in (11,14):
   raise serializers.ValidationError("Informe CPF ou CNPJ com 11 ou 14 dígitos.")
  if not is_valid_cpf_or_cnpj(normalized):
   raise serializers.ValidationError("CPF ou CNPJ inválido. Confira os dígitos informados.")
  if Company.objects.filter(document=normalized).exists():
   raise serializers.ValidationError("Já existe empresa com este documento.")
  return normalized
 def validate_email(self,value):
  if User.objects.filter(email__iexact=value).exists():
   raise serializers.ValidationError("Este e-mail já está em uso.")
  return value.lower()
 def validate(self,attrs):
  if attrs["password"]!=attrs["password_confirm"]:
   raise serializers.ValidationError({"password_confirm":"As senhas não conferem."})
  try:
   validate_password(attrs["password"],user=User(username=attrs["email"],email=attrs["email"]))
  except DjangoValidationError as exc:
   raise serializers.ValidationError({"password":list(exc.messages)})
  return attrs
 @transaction.atomic
 def create(self,validated_data):
  password=validated_data.pop("password")
  validated_data.pop("password_confirm")
  company=Company.objects.create(name=validated_data["company_name"],document=validated_data["document"],email=validated_data["email"],plan_code="starter",active_employee_limit=100)
  user=User.objects.create_user(username=validated_data["email"],email=validated_data["email"],password=password,first_name=validated_data["owner_name"][:150])
  CompanyMembership.objects.create(company=company,user=user,role=CompanyMembership.Role.OWNER)
  return {"company":company,"user":user}
 def to_representation(self,instance):
  return {"company_id":instance["company"].id,"company_name":instance["company"].name,"plan":instance["company"].plan_code,"active_employee_limit":instance["company"].active_employee_limit,"owner_id":instance["user"].id,"email":instance["user"].email}


class LeaveRecordSerializer(serializers.ModelSerializer):
 employee_name=serializers.CharField(source="employee.full_name",read_only=True)
 employee_number=serializers.CharField(source="employee.employee_number",read_only=True)
 duration_days=serializers.SerializerMethodField()
 class Meta:
  model=LeaveRecord
  fields=["id","employee","employee_name","employee_number","kind","start_date","end_date","duration_days","status","notes","vacation_period","created_at","updated_at"]
  read_only_fields=["id","created_at","updated_at"]
 def get_duration_days(self,obj):
  return (obj.end_date-obj.start_date).days+1
 def validate(self,attrs):
  company_id=self.context.get("company_id")
  employee=attrs.get("employee",getattr(self.instance,"employee",None))
  start=attrs.get("start_date",getattr(self.instance,"start_date",None))
  end=attrs.get("end_date",getattr(self.instance,"end_date",None))
  if employee and employee.company_id!=company_id:
   raise serializers.ValidationError({"employee":"O colaborador não pertence a esta empresa."})
  if start and end and end<start:
   raise serializers.ValidationError({"end_date":"A data final não pode ser anterior à data inicial."})
  vacation_period=attrs.get("vacation_period",getattr(self.instance,"vacation_period",None))
  kind=attrs.get("kind",getattr(self.instance,"kind",LeaveRecord.Kind.VACATION))
  if vacation_period and (kind!=LeaveRecord.Kind.VACATION or vacation_period.employee_id!=(employee.id if employee else None)):
   raise serializers.ValidationError({"vacation_period":"Vincule somente férias ao período aquisitivo do mesmo colaborador."})
  status=attrs.get("status",getattr(self.instance,"status",LeaveRecord.Status.REQUESTED))
  if vacation_period and start and end and end>=start and status!=LeaveRecord.Status.CANCELLED:
   other_records=vacation_period.leave_records.exclude(status=LeaveRecord.Status.CANCELLED)
   if self.instance: other_records=other_records.exclude(pk=self.instance.pk)
   already_allocated=sum((item.end_date-item.start_date).days+1 for item in other_records)
   requested_days=(end-start).days+1
   if already_allocated+requested_days>vacation_period.entitlement_days:
    raise serializers.ValidationError({"vacation_period":"O período não possui saldo suficiente para reservar esses dias de férias."})
  if employee and start and end and status!=LeaveRecord.Status.CANCELLED:
   conflicts=LeaveRecord.objects.filter(employee=employee).exclude(status=LeaveRecord.Status.CANCELLED).filter(start_date__lte=end,end_date__gte=start)
   if self.instance:
    conflicts=conflicts.exclude(pk=self.instance.pk)
   if conflicts.exists():
    raise serializers.ValidationError({"start_date":"Este período conflita com outro registro de férias ou afastamento do colaborador. Revise as datas existentes."})
  return attrs



class VacationPeriodSerializer(serializers.ModelSerializer):
 employee_name=serializers.SerializerMethodField()
 employee_number=serializers.SerializerMethodField()
 def get_employee_name(self,obj): return obj.employee.full_name if obj.employee_id else obj.admission.full_name if obj.admission_id else ""
 def get_employee_number(self,obj): return obj.employee.employee_number if obj.employee_id else ""
 days_used=serializers.SerializerMethodField()
 days_reserved=serializers.SerializerMethodField()
 days_available=serializers.SerializerMethodField()
 class Meta:
  model=VacationPeriod
  fields=["id","employee","employee_name","employee_number","acquisition_start","acquisition_end","entitlement_days","days_used","days_reserved","days_available","notes","created_at","updated_at"]
  read_only_fields=["id","days_used","days_reserved","days_available","created_at","updated_at"]
 def _days_for_statuses(self,obj,statuses):
  total=0
  for leave in obj.leave_records.filter(kind=LeaveRecord.Kind.VACATION,status__in=statuses):
   total+=(leave.end_date-leave.start_date).days+1
  return total
 def get_days_used(self,obj):
  return self._days_for_statuses(obj,[LeaveRecord.Status.IN_PROGRESS,LeaveRecord.Status.COMPLETED])
 def get_days_reserved(self,obj):
  return self._days_for_statuses(obj,[LeaveRecord.Status.REQUESTED,LeaveRecord.Status.APPROVED])
 def get_days_available(self,obj):
  return obj.entitlement_days-self.get_days_used(obj)-self.get_days_reserved(obj)
 def validate(self,attrs):
  employee=attrs.get("employee",getattr(self.instance,"employee",None))
  start=attrs.get("acquisition_start",getattr(self.instance,"acquisition_start",None))
  end=attrs.get("acquisition_end",getattr(self.instance,"acquisition_end",None))
  if employee and employee.company_id!=self.context.get("company_id"):
   raise serializers.ValidationError({"employee":"O colaborador não pertence a esta empresa."})
  if start and end and end<start:
   raise serializers.ValidationError({"acquisition_end":"O fim do período aquisitivo não pode ser anterior ao início."})
  if employee and start and end and end>=start:
   conflicts=VacationPeriod.objects.filter(employee=employee,acquisition_start__lte=end,acquisition_end__gte=start)
   if self.instance: conflicts=conflicts.exclude(pk=self.instance.pk)
   if conflicts.exists():
    raise serializers.ValidationError({"acquisition_start":"Este período aquisitivo se sobrepõe a outro período cadastrado para o colaborador."})
  if self.instance:
   allocated_days=sum((item.end_date-item.start_date).days+1 for item in self.instance.leave_records.exclude(status=LeaveRecord.Status.CANCELLED))
   entitlement=attrs.get("entitlement_days",self.instance.entitlement_days)
   if allocated_days>entitlement:
    raise serializers.ValidationError({"entitlement_days":"Os dias de direito não podem ficar abaixo dos dias já reservados ou utilizados."})
  return attrs


class TimeEntrySerializer(serializers.ModelSerializer):
 has_photo=serializers.SerializerMethodField()
 employee_name=serializers.CharField(source="employee.full_name",read_only=True)
 employee_number=serializers.CharField(source="employee.employee_number",read_only=True)
 class Meta:
  model=TimeEntry
  fields=["id","employee","employee_name","employee_number","event_type","occurred_at","notes","has_photo","created_at"]
  read_only_fields=["id","created_at"]
 def get_has_photo(self,obj):
  return bool(obj.photo)
 def validate(self,attrs):
  company_id=self.context.get("company_id")
  employee=attrs.get("employee",getattr(self.instance,"employee",None))
  if employee and employee.company_id!=company_id:
   raise serializers.ValidationError({"employee":"O colaborador não pertence a esta empresa."})
  if employee and not employee.is_active:
   raise serializers.ValidationError({"employee":"Não é possível registrar ponto para colaborador inativo."})
  return attrs


class TimeBankAdjustmentSerializer(serializers.ModelSerializer):
 employee_name=serializers.CharField(source="employee.full_name",read_only=True)
 employee_number=serializers.CharField(source="employee.employee_number",read_only=True)
 class Meta:
  model=TimeBankAdjustment
  fields=["id","employee","employee_name","employee_number","adjustment_date","minutes","reason","created_by","created_at"]
  read_only_fields=["id","created_by","created_at"]
 def validate(self,attrs):
  employee=attrs.get("employee")
  if employee and employee.company_id!=self.context.get("company_id"):
   raise serializers.ValidationError({"employee":"O colaborador não pertence a esta empresa."})
  if employee and not employee.is_active:
   raise serializers.ValidationError({"employee":"Não é possível ajustar o banco de horas de colaborador inativo."})
  if attrs.get("minutes")==0:
   raise serializers.ValidationError({"minutes":"O ajuste deve ser diferente de zero."})
  return attrs


class WorkScheduleSerializer(serializers.ModelSerializer):
 class Meta:
  model=WorkSchedule
  fields=["id","name","schedule_type","start_time","end_time","break_minutes","daily_work_minutes","tolerance_minutes","weekdays","cycle_work_days","cycle_rest_days","is_active","created_at","updated_at"]
  read_only_fields=["id","created_at","updated_at"]
 def validate_name(self,value):
  return validate_unique_name_in_company(self,WorkSchedule,value,"uma escala")
 def validate(self,attrs):
  schedule_type=attrs.get("schedule_type",getattr(self.instance,"schedule_type","fixed"))
  weekdays=attrs.get("weekdays",getattr(self.instance,"weekdays",[]))
  if schedule_type=="custom":
   if not weekdays or any(not isinstance(day,int) or day<0 or day>6 for day in weekdays) or len(set(weekdays))!=len(weekdays):
    raise serializers.ValidationError({"weekdays":"Selecione ao menos um dia válido da semana, sem repetição."})
  if schedule_type=="12x36":
   work_days=attrs.get("cycle_work_days",getattr(self.instance,"cycle_work_days",1))
   rest_days=attrs.get("cycle_rest_days",getattr(self.instance,"cycle_rest_days",1))
   if work_days<1 or rest_days<1 or work_days>15 or rest_days>15:
    raise serializers.ValidationError({"cycle_work_days":"Informe ciclos entre 1 e 15 dias."})
  return attrs


class EmployeeScheduleAssignmentSerializer(serializers.ModelSerializer):
 schedule_name=serializers.CharField(source="schedule.name",read_only=True,allow_null=True)
 assigned_by_name=serializers.SerializerMethodField()
 class Meta:
  model=EmployeeScheduleAssignment
  fields=["id","schedule","schedule_name","effective_from","effective_to","cycle_anchor","assigned_by_name","created_at"]
  read_only_fields=fields
 def get_assigned_by_name(self,obj):
  if not obj.assigned_by: return None
  return obj.assigned_by.get_full_name() or obj.assigned_by.get_username()


class EmployeeDocumentSerializer(serializers.ModelSerializer):
 employee_name=serializers.SerializerMethodField()
 employee_number=serializers.SerializerMethodField()
 admission=serializers.PrimaryKeyRelatedField(read_only=True)
 separation=serializers.PrimaryKeyRelatedField(read_only=True)
 training=serializers.PrimaryKeyRelatedField(read_only=True)
 def get_employee_name(self,obj):
  if obj.employee_id: return obj.employee.full_name
  if obj.admission_id: return obj.admission.full_name
  return obj.separation.employee.full_name if obj.separation_id else ""
 def get_employee_number(self,obj): return obj.employee.employee_number if obj.employee_id else ""
 download_url=serializers.SerializerMethodField()
 file=serializers.FileField(write_only=True,required=True)
 class Meta:
  model=EmployeeDocument
  fields=["id","employee","admission","separation","training","employee_name","employee_number","category","title","description","issued_at","expires_at","file","original_filename","content_type","file_size","download_url","uploaded_by","created_at","updated_at"]
  read_only_fields=["id","original_filename","content_type","file_size","download_url","uploaded_by","created_at","updated_at"]
 def get_download_url(self,obj):
  request=self.context.get("request")
  path=f"/api/companies/{obj.company_id}/documents/{obj.id}/download/"
  return request.build_absolute_uri(path) if request else path
 def validate(self,attrs):
  employee=attrs.get("employee",getattr(self.instance,"employee",None))
  admission=attrs.get("admission",getattr(self.instance,"admission",self.context.get("admission")))
  separation=attrs.get("separation",getattr(self.instance,"separation",self.context.get("separation")))
  training=attrs.get("training",getattr(self.instance,"training",self.context.get("training")))
  if employee and employee.company_id!=self.context.get("company_id"):
   raise serializers.ValidationError({"employee":"O colaborador não pertence a esta empresa."})
  if admission and admission.company_id!=self.context.get("company_id"):
   raise serializers.ValidationError({"admission":"A admissão não pertence a esta empresa."})
  if training and training.company_id!=self.context.get("company_id"):
   raise serializers.ValidationError({"training":"O treinamento não pertence a esta empresa."})
  if training and employee and training.employee_id!=employee.id:
   raise serializers.ValidationError({"employee":"O colaborador não corresponde ao treinamento informado."})
  if training and (admission or separation):
   raise serializers.ValidationError({"training":"O certificado não pode pertencer simultaneamente a outro processo."})
  if separation and separation.company_id!=self.context.get("company_id"):
   raise serializers.ValidationError({"separation":"O desligamento não pertence a esta empresa."})
  if admission and separation:
   raise serializers.ValidationError({"employee":"O documento não pode pertencer simultaneamente a uma admissão e a um desligamento."})
  if admission and employee and admission.employee_id!=employee.id:
   raise serializers.ValidationError({"employee":"O colaborador não corresponde à admissão informada."})
  if separation and employee and separation.employee_id!=employee.id:
   raise serializers.ValidationError({"employee":"O colaborador não corresponde ao desligamento informado."})
  if not employee and not admission and not separation and not training:
   raise serializers.ValidationError({"employee":"Vincule o documento a um colaborador, admissão ou desligamento."})
  issued=attrs.get("issued_at",getattr(self.instance,"issued_at",None))
  expires=attrs.get("expires_at",getattr(self.instance,"expires_at",None))
  if issued and expires and expires<issued:
   raise serializers.ValidationError({"expires_at":"A validade não pode ser anterior à emissão."})
  upload=attrs.get("file")
  if upload:
   if upload.size>10*1024*1024:
    raise serializers.ValidationError({"file":"O arquivo não pode ultrapassar 10 MB."})
   allowed={"application/pdf","image/jpeg","image/png"}
   if upload.content_type not in allowed:
    raise serializers.ValidationError({"file":"Formato não permitido. Envie PDF, JPG ou PNG."})
   signatures={"application/pdf":(b"%PDF-",),"image/jpeg":(b"\xff\xd8\xff",),"image/png":(b"\x89PNG\r\n\x1a\n",)}
   upload.seek(0)
   head=upload.read(8)
   upload.seek(0)
   if not head.startswith(signatures[upload.content_type]):
    raise serializers.ValidationError({"file":"O conteúdo do arquivo não corresponde ao formato informado. Envie um PDF, JPG ou PNG válido."})
  return attrs
 def create(self,validated_data):
  upload=validated_data["file"]
  validated_data["original_filename"]=upload.name[:255]
  validated_data["content_type"]=getattr(upload,"content_type","")[:120]
  validated_data["file_size"]=upload.size
  return super().create(validated_data)
 def update(self,instance,validated_data):
  upload=validated_data.get("file")
  if upload:
   validated_data["original_filename"]=upload.name[:255]
   validated_data["content_type"]=getattr(upload,"content_type","")[:120]
   validated_data["file_size"]=upload.size
  return super().update(instance,validated_data)


class EmployeeAdmissionSerializer(serializers.ModelSerializer):
 employee_id=serializers.IntegerField(read_only=True)
 class Meta:
  model=EmployeeAdmission
  fields=["id","full_name","cpf","email","phone","employee_number","job_title","department","unit","birth_date","planned_hire_date","weekly_hours","required_documents","notes","status","employee_id","completed_at","created_at","updated_at"]
  read_only_fields=["id","status","employee_id","completed_at","created_at","updated_at"]
 def validate(self,attrs):
  company_id=self.context.get("company_id")
  department=attrs.get("department",getattr(self.instance,"department",None))
  unit=attrs.get("unit",getattr(self.instance,"unit",None))
  if department and department.company_id!=company_id: raise serializers.ValidationError({"department":"O departamento não pertence a esta empresa."})
  if unit and unit.company_id!=company_id: raise serializers.ValidationError({"unit":"A unidade não pertence a esta empresa."})
  cpf=attrs.get("cpf",getattr(self.instance,"cpf",""))
  if cpf:
   digits="".join(ch for ch in cpf if ch.isdigit())
   if len(digits)!=11: raise serializers.ValidationError({"cpf":"Informe um CPF com 11 dígitos."})
   if not is_valid_cpf(digits): raise serializers.ValidationError({"cpf":"Informe um CPF válido."})
   attrs["cpf"]=digits
  docs=attrs.get("required_documents",getattr(self.instance,"required_documents",[]))
  allowed={"identity","address","education","contract","occupational","benefit"}
  if not isinstance(docs,list) or any(item not in allowed for item in docs) or len(docs)!=len(set(docs)):
   raise serializers.ValidationError({"required_documents":"A lista de documentos contém itens inválidos ou repetidos."})
  return attrs


class EmployeeSeparationSerializer(serializers.ModelSerializer):
 employee_name=serializers.CharField(source="employee.full_name",read_only=True)
 employee_number=serializers.CharField(source="employee.employee_number",read_only=True)
 responsible_name=serializers.SerializerMethodField()
 approved_by_name=serializers.SerializerMethodField()
 class Meta:
  model=EmployeeSeparation
  fields=["id","employee","employee_name","employee_number","reason","request_date","planned_last_working_day","termination_date","status","notes","checklist","homologation_checklist","approved_by","approved_by_name","approved_at","approval_notes","responsible","responsible_name","completed_at","created_at","updated_at"]
  read_only_fields=["id","responsible","responsible_name","approved_by","approved_by_name","approved_at","completed_at","created_at","updated_at"]
 def get_responsible_name(self,obj): return obj.responsible.get_full_name() or obj.responsible.get_username()
 def get_approved_by_name(self,obj): return (obj.approved_by.get_full_name() or obj.approved_by.get_username()) if obj.approved_by_id else ""
 def validate(self,attrs):
  employee=attrs.get("employee",getattr(self.instance,"employee",None))
  if self.instance and self.instance.approved_at and any(key in attrs for key in ["checklist","homologation_checklist","termination_date","reason","request_date","planned_last_working_day"]):
   raise serializers.ValidationError({"approval":"O processo homologado não pode ser alterado."})
  status=attrs.get("status")
  if status in [EmployeeSeparation.Status.COMPLETED,EmployeeSeparation.Status.CANCELLED]:
   raise serializers.ValidationError({"status":"Use a ação específica para encerrar o processo."})
  if employee and employee.company_id!=self.context.get("company_id"):
   raise serializers.ValidationError({"employee":"O colaborador não pertence a esta empresa."})
  if employee and not employee.is_active and (not self.instance or self.instance.status not in [EmployeeSeparation.Status.COMPLETED,EmployeeSeparation.Status.CANCELLED]):
   raise serializers.ValidationError({"employee":"Somente colaboradores ativos podem iniciar um desligamento."})
  request_date=attrs.get("request_date",getattr(self.instance,"request_date",None))
  planned=attrs.get("planned_last_working_day",getattr(self.instance,"planned_last_working_day",None))
  termination=attrs.get("termination_date",getattr(self.instance,"termination_date",None))
  if request_date and planned and planned<request_date:
   raise serializers.ValidationError({"planned_last_working_day":"A data prevista não pode ser anterior à solicitação."})
  if termination and request_date and termination<request_date:
   raise serializers.ValidationError({"termination_date":"A data efetiva não pode ser anterior à solicitação."})
  checklist=attrs.get("checklist",getattr(self.instance,"checklist",[]))
  homologation=attrs.get("homologation_checklist",getattr(self.instance,"homologation_checklist",[]))
  if not isinstance(homologation,list) or any(not isinstance(item,dict) or not item.get("key") or not item.get("label") or not isinstance(item.get("done"),bool) for item in homologation):
   raise serializers.ValidationError({"homologation_checklist":"A homologação contém itens inválidos."})
  if len({item["key"] for item in homologation})!=len(homologation):
   raise serializers.ValidationError({"homologation_checklist":"Não repita itens na homologação."})
  if not isinstance(checklist,list) or any(not isinstance(item,dict) or not item.get("key") or not item.get("label") or not isinstance(item.get("done"),bool) for item in checklist):
   raise serializers.ValidationError({"checklist":"A lista de conferência contém itens inválidos."})
  if len({item["key"] for item in checklist})!=len(checklist):
   raise serializers.ValidationError({"checklist":"Não repita itens na lista de conferência."})
  return attrs


class EmployeeTrainingSerializer(serializers.ModelSerializer):
 certificate_documents=serializers.SerializerMethodField()
 employee_name=serializers.CharField(source="employee.full_name",read_only=True)
 employee_number=serializers.CharField(source="employee.employee_number",read_only=True)
 created_by_name=serializers.SerializerMethodField()
 class Meta:
  model=EmployeeTraining
  fields=["id","employee","employee_name","employee_number","certificate_documents","course_name","provider","training_type","start_date","end_date","workload_hours","status","notes","created_by_name","created_at","updated_at"]
  read_only_fields=["id","employee_name","employee_number","created_by_name","created_at","updated_at"]
 def get_created_by_name(self,obj): return obj.created_by.get_full_name() or obj.created_by.get_username()
 def get_certificate_documents(self,obj):
  request=self.context.get("request")
  return [{"id":doc.id,"title":doc.title,"original_filename":doc.original_filename,"file_size":doc.file_size,"download_url":request.build_absolute_uri(f"/api/companies/{doc.company_id}/documents/{doc.id}/download/") if request else f"/api/companies/{doc.company_id}/documents/{doc.id}/download/"} for doc in obj.certificate_documents.all()]
 def validate(self,attrs):
  employee=attrs.get("employee",getattr(self.instance,"employee",None))
  if employee and employee.company_id!=self.context.get("company_id"):
   raise serializers.ValidationError({"employee":"O colaborador não pertence a esta empresa."})
  start=attrs.get("start_date",getattr(self.instance,"start_date",None))
  end=attrs.get("end_date",getattr(self.instance,"end_date",None))
  if start and end and end<start:
   raise serializers.ValidationError({"end_date":"A data final não pode ser anterior à data inicial."})
  hours=attrs.get("workload_hours",getattr(self.instance,"workload_hours",0))
  if hours is not None and hours<0:
   raise serializers.ValidationError({"workload_hours":"A carga horária não pode ser negativa."})
  return attrs


class EmployeeTrainingRequirementSerializer(serializers.ModelSerializer):
 department_name=serializers.CharField(source="department.name",read_only=True)
 class Meta:
  model=EmployeeTrainingRequirement
  fields=["id","course_name","department","department_name","job_title","workload_hours","validity_months","due_soon_days","is_active","notes","created_at","updated_at"]
  read_only_fields=["id","department_name","created_at","updated_at"]
 def validate(self,attrs):
  department=attrs.get("department",getattr(self.instance,"department",None))
  if department and department.company_id!=self.context.get("company_id"):
   raise serializers.ValidationError({"department":"O departamento não pertence a esta empresa."})
  hours=attrs.get("workload_hours",getattr(self.instance,"workload_hours",0))
  if hours is not None and hours<0:
   raise serializers.ValidationError({"workload_hours":"A carga horária não pode ser negativa."})
  validity=attrs.get("validity_months",getattr(self.instance,"validity_months",None))
  if validity is not None and validity<1:
   raise serializers.ValidationError({"validity_months":"Informe pelo menos 1 mês ou deixe vazio para validade sem prazo."})
  due=attrs.get("due_soon_days",getattr(self.instance,"due_soon_days",30))
  if due<1 or due>365:
   raise serializers.ValidationError({"due_soon_days":"O aviso deve ficar entre 1 e 365 dias."})
  return attrs
