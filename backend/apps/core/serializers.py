from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from .models import Company,CompanyMembership,CompanyUnit,Department,Employee,LeaveRecord,TimeEntry,TimeBankAdjustment

User=get_user_model()

class MembershipSerializer(serializers.ModelSerializer):
 company_name=serializers.CharField(source="company.name",read_only=True)
 class Meta:
  model=CompanyMembership
  fields=["id","company","company_name","role","is_active"]

class CompanyUnitSerializer(serializers.ModelSerializer):
 class Meta:
  model=CompanyUnit
  fields=["id","name","code","is_active"]
  read_only_fields=["id"]

class DepartmentSerializer(serializers.ModelSerializer):
 class Meta:
  model=Department
  fields=["id","name","is_active"]
  read_only_fields=["id"]

class EmployeeSerializer(serializers.ModelSerializer):
 company=serializers.IntegerField(source="company_id",read_only=True)
 unit_name=serializers.CharField(source="unit.name",read_only=True)
 department_name=serializers.CharField(source="department.name",read_only=True)
 class Meta:
  model=Employee
  fields=["id","company","unit","unit_name","department","department_name","employee_number","full_name","email","job_title","birth_date","hire_date","weekly_hours","work_start_time","daily_work_minutes","tolerance_minutes","is_active","created_at","updated_at"]
  read_only_fields=["id","company","created_at","updated_at"]
 def validate(self,attrs):
  company_id=self.context.get("company_id")
  unit=attrs.get("unit",getattr(self.instance,"unit",None))
  department=attrs.get("department",getattr(self.instance,"department",None))
  if unit and unit.company_id!=company_id:
   raise serializers.ValidationError({"unit":"A unidade não pertence a esta empresa."})
  if department and department.company_id!=company_id:
   raise serializers.ValidationError({"department":"O departamento não pertence a esta empresa."})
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
  fields=["id","employee","employee_name","employee_number","kind","start_date","end_date","duration_days","status","notes","created_at","updated_at"]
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
  return attrs


class TimeEntrySerializer(serializers.ModelSerializer):
 employee_name=serializers.CharField(source="employee.full_name",read_only=True)
 employee_number=serializers.CharField(source="employee.employee_number",read_only=True)
 class Meta:
  model=TimeEntry
  fields=["id","employee","employee_name","employee_number","event_type","occurred_at","notes","created_at"]
  read_only_fields=["id","created_at"]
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
