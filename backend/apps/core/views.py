from django.conf import settings
from django.db import connection,transaction,models
import hashlib,json
from PIL import Image,UnidentifiedImageError
from django.shortcuts import get_object_or_404
from django.http import FileResponse,Http404,HttpResponse
import csv
from datetime import date,datetime,timedelta
import calendar
from django.utils import timezone
from rest_framework import generics
from rest_framework.decorators import api_view,permission_classes,parser_classes,throttle_classes
from rest_framework.exceptions import PermissionDenied,ValidationError
from rest_framework.permissions import AllowAny,IsAdminUser
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser,FormParser
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView
from .permissions import CompanyStaffAccess
from .validators import csv_safe,format_cpf,only_digits
from .importers import read_employee_rows
from .indicators import turnover_rate,tenure_months
from .models import Company,CompanyMembership,CompanyUnit,Department,Employee,LeaveRecord,TimeEntry,AttendanceClosure,TimeBankAdjustment,WorkSchedule,EmployeeScheduleAssignment,VacationPeriod,AttendanceReview,AuditEvent,HRNotification,EmployeeDocument,EmployeeAdmission,EmployeeSeparation,EmployeeSeparationSignature,EmployeeTraining,EmployeeTrainingRequirement
from .services.hr_notifications import refresh_company_hr_notifications
from .serializers import MembershipSerializer,CompanyUnitSerializer,DepartmentSerializer,EmployeeSerializer,CompanyRegistrationSerializer,LeaveRecordSerializer,TimeEntrySerializer,TimeBankAdjustmentSerializer,WorkScheduleSerializer,EmployeeScheduleAssignmentSerializer,VacationPeriodSerializer,EmployeeDocumentSerializer,EmployeeAdmissionSerializer,EmployeeSeparationSerializer,EmployeeTrainingSerializer,EmployeeTrainingRequirementSerializer


def write_audit_event(request,company,action,entity_type,description,employee=None,metadata=None,entity_id=None):
 if not request or not getattr(request,"user",None) or not request.user.is_authenticated:
  return None
 forwarded=request.META.get("HTTP_X_FORWARDED_FOR","")
 ip=forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
 return AuditEvent.objects.create(company=company,actor=request.user,action=action,entity_type=entity_type,entity_id=str(entity_id or ""),employee=employee,description=description,metadata=metadata or {},ip_address=ip or None,user_agent=request.META.get("HTTP_USER_AGENT","")[:500])

@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
 try:
  connection.ensure_connection()
  return Response({"status":"ok","database":"ok"})
 except Exception as exc:
  import logging
  logging.getLogger(__name__).exception("Health database check failed: %s", type(exc).__name__)
  return Response({"status":"degraded","database":"unavailable"},status=503)

class ThrottledTokenObtainPairView(TokenObtainPairView):
 """Login JWT com limite de tentativas por origem (proteção contra força bruta)."""
 throttle_classes=[ScopedRateThrottle]
 throttle_scope="login"


class CompanyRegistrationView(generics.CreateAPIView):
 serializer_class=CompanyRegistrationSerializer
 # Somente administradores da plataforma podem provisionar novas empresas.
 permission_classes=[IsAdminUser]

 def create(self,request,*args,**kwargs):
  try:
   return super().create(request,*args,**kwargs)
  except Exception:
   import logging
   logging.getLogger(__name__).exception("Unhandled error during company registration")
   raise

class MyCompaniesView(generics.ListAPIView):
 serializer_class=MembershipSerializer
 permission_classes=[CompanyStaffAccess]
 def get_queryset(self):
  return CompanyMembership.objects.filter(user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE).select_related("company")

class TenantListCreateView(generics.ListCreateAPIView):
 permission_classes=[CompanyStaffAccess]
 model=None
 serializer_class=None
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  return context
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  return self.model.objects.filter(company_id=self.kwargs["company_id"],company__memberships__user=self.request.user,company__memberships__is_active=True,company__status=Company.Status.ACTIVE).distinct()
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode realizar este cadastro.")
  serializer.save(company=membership.company)

ACTIVE_EMPLOYEE_COUNT=models.Count("employees",filter=models.Q(employees__is_active=True),distinct=True)


class CompanyUnitListCreateView(TenantListCreateView):
 model=CompanyUnit
 serializer_class=CompanyUnitSerializer
 def get_queryset(self):
  return super().get_queryset().annotate(active_employee_total=ACTIVE_EMPLOYEE_COUNT).order_by("name")

class DepartmentListCreateView(TenantListCreateView):
 model=Department
 serializer_class=DepartmentSerializer
 def get_queryset(self):
  return super().get_queryset().annotate(active_employee_total=ACTIVE_EMPLOYEE_COUNT).order_by("name")


class TenantCatalogDetailView(generics.RetrieveUpdateAPIView):
 """Consulta e edição (inclusive inativação) de unidades e departamentos da empresa."""
 permission_classes=[CompanyStaffAccess]
 http_method_names=["get","patch","head","options"]
 model=None
 entity_label=""
 entity_singular=""
 audit_prefix=""
 def get_queryset(self):
  return self.model.objects.filter(company_id=self.kwargs["company_id"],company__memberships__user=self.request.user,company__memberships__is_active=True,company__status=Company.Status.ACTIVE).annotate(active_employee_total=ACTIVE_EMPLOYEE_COUNT).distinct()
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  return context
 @transaction.atomic
 def perform_update(self,serializer):
  membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied(f"Seu perfil não pode alterar {self.entity_label}.")
  item=serializer.save()
  write_audit_event(self.request,membership.company,f"{self.audit_prefix}.updated",self.audit_prefix,f"Cadastro de {self.entity_singular} {item.name} atualizado.",metadata={"is_active":item.is_active},entity_id=item.id)

class CompanyUnitDetailView(TenantCatalogDetailView):
 model=CompanyUnit
 serializer_class=CompanyUnitSerializer
 entity_label="unidades"
 entity_singular="unidade"
 audit_prefix="unit"

class DepartmentDetailView(TenantCatalogDetailView):
 model=Department
 serializer_class=DepartmentSerializer
 entity_label="departamentos"
 entity_singular="departamento"
 audit_prefix="department"

def can_view_personal_data(user,company_id):
 """Somente proprietário, administrador e RH visualizam dados pessoais completos (ex.: CPF)."""
 return CompanyMembership.objects.filter(company_id=company_id,user=user,is_active=True,role__in=["owner","admin","hr"]).exists()


def apply_employee_filters(queryset,params):
 """Filtros opcionais de colaboradores: search, active (true/false), department e unit."""
 search=(params.get("search") or "").strip()
 if search:
  queryset=queryset.filter(models.Q(full_name__icontains=search)|models.Q(employee_number__icontains=search)|models.Q(email__icontains=search)|models.Q(job_title__icontains=search))
 active=(params.get("active") or "").strip().lower()
 if active in ("true","false"):
  queryset=queryset.filter(is_active=(active=="true"))
 elif active:
  raise ValidationError({"active":"Use true ou false."})
 for key in ("department","unit"):
  raw=(params.get(key) or "").strip()
  if raw:
   try: queryset=queryset.filter(**{f"{key}_id":int(raw)})
   except ValueError: raise ValidationError({key:"Informe o identificador numérico."})
 return queryset


class EmployeeListCreateView(TenantListCreateView):
 model=Employee
 serializer_class=EmployeeSerializer
 def get_queryset(self):
  return apply_employee_filters(super().get_queryset().select_related("unit","department"),self.request.query_params)
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  context["can_view_cpf"]=can_view_personal_data(self.request.user,self.kwargs["company_id"])
  return context
 @transaction.atomic
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode cadastrar colaboradores.")
  company=Company.objects.select_for_update().get(pk=membership.company_id)
  active_count=Employee.objects.filter(company=company,is_active=True).count()
  if active_count>=company.active_employee_limit:
   raise ValidationError({"limit":f"O plano {company.plan_code.upper()} permite até {company.active_employee_limit} colaboradores ativos. Inative um cadastro ou faça upgrade."})
  employee=serializer.save(company=company)
  record_employee_schedule(employee,self.request.user)
  write_audit_event(self.request,company,"employee.created","employee",f"Colaborador {employee.full_name} cadastrado.",employee,{"employee_number":employee.employee_number},employee.id)
 @transaction.atomic
 def perform_update(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode alterar colaboradores.")
  company=Company.objects.select_for_update().get(pk=membership.company_id)
  employee=self.get_object()
  if not employee.is_active and serializer.validated_data.get("is_active",True):
   if Employee.objects.filter(company=company,is_active=True).count()>=company.active_employee_limit:
    raise ValidationError({"limit":f"O plano permite até {company.active_employee_limit} colaboradores ativos."})
  old_schedule=employee.work_schedule_id
  old_anchor=employee.schedule_cycle_anchor
  updated=serializer.save()
  if updated.work_schedule_id!=old_schedule or updated.schedule_cycle_anchor!=old_anchor:
   record_employee_schedule(updated,self.request.user)


class EmployeeDetailView(generics.RetrieveUpdateAPIView):
 serializer_class=EmployeeSerializer
 permission_classes=[CompanyStaffAccess]
 def get_queryset(self):
  return Employee.objects.filter(
   company_id=self.kwargs["company_id"],
   company__memberships__user=self.request.user,
   company__memberships__is_active=True,
   company__status=Company.Status.ACTIVE
  ).select_related("company","unit","department").distinct()
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  context["can_view_cpf"]=can_view_personal_data(self.request.user,self.kwargs["company_id"])
  return context
 def perform_update(self,serializer):
  membership=get_object_or_404(
   CompanyMembership.objects.select_related("company"),
   company_id=self.kwargs["company_id"],
   user=self.request.user,
   is_active=True,
   company__status=Company.Status.ACTIVE
  )
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode alterar colaboradores.")
  with transaction.atomic():
   company=Company.objects.select_for_update().get(pk=membership.company_id)
   employee=self.get_object()
   if not employee.is_active and serializer.validated_data.get("is_active",True):
    if Employee.objects.filter(company=company,is_active=True).count()>=company.active_employee_limit:
     raise ValidationError({"limit":f"O plano {company.plan_code.upper()} permite até {company.active_employee_limit} colaboradores ativos."})
   old_schedule=employee.work_schedule_id
   old_anchor=employee.schedule_cycle_anchor
   updated=serializer.save()
   if updated.work_schedule_id!=old_schedule or updated.schedule_cycle_anchor!=old_anchor:
    record_employee_schedule(updated,self.request.user)
   write_audit_event(self.request,company,"employee.updated","employee",f"Cadastro de {updated.full_name} atualizado.",updated,{"employee_number":updated.employee_number},updated.id)


@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def employee_export_csv(request,company_id):
 """Exporta colaboradores em CSV (separador ponto e vírgula, UTF-8 com BOM, aberto direto no Excel)."""
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem exportar colaboradores.")
 queryset=apply_employee_filters(Employee.objects.filter(company=membership.company).select_related("unit","department").order_by("full_name"),request.query_params)
 today=timezone.localdate()
 response=HttpResponse(content_type="text/csv; charset=utf-8")
 response["Content-Disposition"]=f'attachment; filename="colaboradores-{membership.company_id}-{today:%Y%m%d}.csv"'
 response["Cache-Control"]="private, no-store, max-age=0"
 response["X-Content-Type-Options"]="nosniff"
 response.write("\ufeff")
 writer=csv.writer(response,delimiter=";")
 writer.writerow(["Matrícula","Nome","CPF","E-mail","Cargo","Departamento","Unidade","Admissão","Nascimento","Jornada semanal (h)","Situação"])
 count=0
 for employee in queryset:
  writer.writerow([csv_safe(employee.employee_number),csv_safe(employee.full_name),csv_safe(format_cpf(employee.cpf) if employee.cpf else ""),csv_safe(employee.email),csv_safe(employee.job_title),csv_safe(employee.department.name if employee.department else ""),csv_safe(employee.unit.name if employee.unit else ""),employee.hire_date.strftime("%d/%m/%Y") if employee.hire_date else "",employee.birth_date.strftime("%d/%m/%Y") if employee.birth_date else "",str(employee.weekly_hours).replace(".",","),"Ativo" if employee.is_active else "Inativo"])
  count+=1
 write_audit_event(request,membership.company,"employee.exported","employee",f"Lista de colaboradores exportada em CSV ({count} registros).",metadata={"count":count,"filters":{key:value for key,value in request.query_params.items() if key in ("search","active","department","unit")}})
 return response


@api_view(["POST"])
@permission_classes([CompanyStaffAccess])
@parser_classes([MultiPartParser,FormParser])
def employee_import_csv(request,company_id):
 """Importa colaboradores de uma planilha CSV.

 Sem `confirm=true` apenas valida e devolve a pré-visualização (nada é gravado). Com `confirm=true`
 grava tudo de uma vez ou nada: qualquer linha com erro, ou estouro do limite do plano, cancela a importação.
 """
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem importar colaboradores.")
 upload=request.FILES.get("file")
 if not upload: raise ValidationError({"file":"Envie a planilha CSV."})
 confirm=str(request.data.get("confirm","")).lower()=="true"
 create_missing=str(request.data.get("create_missing","")).lower()=="true"
 rows,file_error=read_employee_rows(upload.read())
 if file_error: raise ValidationError({"file":file_error})
 departments={item.name.lower():item.id for item in Department.objects.filter(company=membership.company,is_active=True)}
 units={item.name.lower():item.id for item in CompanyUnit.objects.filter(company=membership.company,is_active=True)}
 inactive_names={"department":{item.name.lower() for item in Department.objects.filter(company=membership.company,is_active=False)},"unit":{item.name.lower() for item in CompanyUnit.objects.filter(company=membership.company,is_active=False)}}
 pending_names={"department":{},"unit":{}}
 seen_numbers={};seen_cpfs={}
 report=[];valid_rows=[]
 for row in rows:
  data=dict(row["data"]);errors=dict(row["errors"]);extra={}
  for field,catalog,label in (("department",departments,"Departamento"),("unit",units,"Unidade")):
   name=data.pop(field,None)
   if name:
    found=catalog.get(name.lower())
    if found is not None: data[field]=found
    elif name.lower() in inactive_names[field]: errors[field]=f"{label} inativo(a): {name}. Reative-o(a) antes de importar."
    elif create_missing:
     pending_names[field].setdefault(name.lower(),name)
     extra[field]=name.lower()
    else: errors[field]=f"{label} não cadastrado(a): {name}."
  number=data.get("employee_number","").strip()
  if number:
   if number in seen_numbers: errors["employee_number"]=f"Matrícula repetida na planilha (linha {seen_numbers[number]})."
   else: seen_numbers[number]=row["line"]
  digits=only_digits(data.get("cpf",""))
  if digits:
   if digits in seen_cpfs: errors["cpf"]=f"CPF repetido na planilha (linha {seen_cpfs[digits]})."
   else: seen_cpfs[digits]=row["line"]
  serializer=EmployeeSerializer(data=data,context={"company_id":membership.company_id,"can_view_cpf":True})
  if not serializer.is_valid():
   for field,messages in serializer.errors.items(): errors.setdefault(field,str(messages[0]) if isinstance(messages,list) else str(messages))
  if errors: report.append({"line":row["line"],"errors":errors})
  else: valid_rows.append((serializer,extra))
 active_count=Employee.objects.filter(company=membership.company,is_active=True).count()
 limit_error=None
 if active_count+len(rows)>membership.company.active_employee_limit:
  limit_error=f"O plano {membership.company.plan_code.upper()} permite até {membership.company.active_employee_limit} colaboradores ativos; a importação levaria a {active_count+len(rows)}."
 summary={"total":len(rows),"valid":len(valid_rows),"invalid":len(report),"errors":report,"limit_error":limit_error,"confirmed":False,"created":0,"to_create":{"departments":sorted(pending_names["department"].values()),"units":sorted(pending_names["unit"].values())}}
 if not confirm: return Response(summary)
 if report or limit_error: return Response(summary,status=400)
 with transaction.atomic():
  company=Company.objects.select_for_update().get(pk=membership.company_id)
  if Employee.objects.filter(company=company,is_active=True).count()+len(valid_rows)>company.active_employee_limit:
   summary["limit_error"]="O limite do plano foi atingido durante a importação."
   return Response(summary,status=400)
  created_catalog={"department":{},"unit":{}}
  for field,model in (("department",Department),("unit",CompanyUnit)):
   for key,name in pending_names[field].items():
    created_catalog[field][key]=model.objects.create(company=company,name=name)
  for serializer,extra in valid_rows:
   employee=serializer.save(company=company,**{field:created_catalog[field][key] for field,key in extra.items()})
   record_employee_schedule(employee,request.user)
  write_audit_event(request,company,"employee.imported","employee",f"{len(valid_rows)} colaboradores importados por planilha CSV.",metadata={"count":len(valid_rows)})
 summary.update({"confirmed":True,"created":len(valid_rows)})
 return Response(summary,status=201)


@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def employee_import_template(request,company_id):
 """Modelo de planilha para a importação de colaboradores."""
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem importar colaboradores.")
 response=HttpResponse(content_type="text/csv; charset=utf-8")
 response["Content-Disposition"]='attachment; filename="modelo-importacao-colaboradores.csv"'
 response.write("\ufeff")
 writer=csv.writer(response,delimiter=";")
 writer.writerow(["Matrícula","Nome","CPF","E-mail","Cargo","Departamento","Unidade","Admissão","Nascimento","Jornada semanal (h)"])
 writer.writerow(["0001","Maria da Silva","529.982.247-25","maria@empresa.com.br","Analista de RH","Recursos Humanos","Matriz","10/03/2025","15/08/1992","44,00"])
 return response


@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def hr_indicators(request,company_id):
 """Indicadores de RH: headcount por departamento/unidade, admissões, desligamentos e turnover (12 meses)."""
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem ver os indicadores.")
 company=membership.company
 today=timezone.localdate()
 try: window_start=today.replace(year=today.year-1)
 except ValueError: window_start=today.replace(year=today.year-1,day=28)
 active=Employee.objects.filter(company=company,is_active=True)
 active_total=active.count()
 hires=Employee.objects.filter(company=company,hire_date__gt=window_start,hire_date__lte=today).count()
 separations=EmployeeSeparation.objects.filter(company=company,status=EmployeeSeparation.Status.COMPLETED).filter(
  models.Q(termination_date__gt=window_start,termination_date__lte=today)|models.Q(termination_date__isnull=True,completed_at__date__gt=window_start,completed_at__date__lte=today)).count()
 def grouped(field):
  rows=active.values(f"{field}__name").annotate(total=models.Count("id")).order_by("-total",f"{field}__name")
  return [{"name":row[f"{field}__name"] or "Sem "+("departamento" if field=="department" else "unidade"),"total":row["total"]} for row in rows]
 hire_dates=list(active.exclude(hire_date__isnull=True).values_list("hire_date",flat=True))
 average_tenure=round(sum(tenure_months(item,today) for item in hire_dates)/len(hire_dates),1) if hire_dates else None
 return Response({
  "as_of":today.isoformat(),
  "window_start":window_start.isoformat(),
  "active_total":active_total,
  "inactive_total":Employee.objects.filter(company=company,is_active=False).count(),
  "plan_limit":company.active_employee_limit,
  "hires_12m":hires,
  "separations_12m":separations,
  "turnover_12m_percent":turnover_rate(active_total,hires,separations),
  "average_tenure_months":average_tenure,
  "by_department":grouped("department"),
  "by_unit":grouped("unit"),
 })


class LeaveRecordListCreateView(TenantListCreateView):
 model=LeaveRecord
 serializer_class=LeaveRecordSerializer
 def get_queryset(self):
  return super().get_queryset().select_related("employee","vacation_period").order_by("-start_date","employee__full_name")
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  return context
 @transaction.atomic
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode cadastrar férias ou afastamentos.")
  company=Company.objects.select_for_update().get(pk=membership.company_id)
  record=serializer.save(company=company)
  write_audit_event(self.request,company,"leave.created","leave",f"Registro de {record.get_kind_display()} criado para {record.employee.full_name}.",record.employee,{"start_date":record.start_date.isoformat(),"end_date":record.end_date.isoformat(),"status":record.status},record.id)

class LeaveRecordDetailView(generics.RetrieveUpdateAPIView):
 serializer_class=LeaveRecordSerializer
 permission_classes=[CompanyStaffAccess]
 def get_queryset(self):
  return LeaveRecord.objects.filter(
   company_id=self.kwargs["company_id"],
   company__memberships__user=self.request.user,
   company__memberships__is_active=True,
   company__status=Company.Status.ACTIVE
  ).select_related("employee").distinct()
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  return context
 def perform_update(self,serializer):
  membership=get_object_or_404(
   CompanyMembership.objects.select_related("company"),
   company_id=self.kwargs["company_id"],user=self.request.user,
   is_active=True,company__status=Company.Status.ACTIVE
  )
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode alterar férias ou afastamentos.")
  record=serializer.save()
  write_audit_event(self.request,record.company,"leave.updated","leave",f"Registro de afastamento de {record.employee.full_name} atualizado.",record.employee,{"status":record.status,"start_date":record.start_date.isoformat(),"end_date":record.end_date.isoformat()},record.id)



class EmployeeLeaveHistoryView(generics.ListAPIView):
 serializer_class=LeaveRecordSerializer
 permission_classes=[CompanyStaffAccess]
 def get_queryset(self):
  return LeaveRecord.objects.filter(
   company_id=self.kwargs["company_id"],
   employee_id=self.kwargs["employee_id"],
   company__memberships__user=self.request.user,
   company__memberships__is_active=True,
   company__status=Company.Status.ACTIVE
  ).select_related("employee","vacation_period").order_by("-start_date","-created_at").distinct()
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  return context


class VacationPeriodListCreateView(TenantListCreateView):
 model=VacationPeriod
 serializer_class=VacationPeriodSerializer
 def get_queryset(self):
  return super().get_queryset().select_related("employee").prefetch_related("leave_records").order_by("-acquisition_start","employee__full_name")
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  return context
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode cadastrar períodos aquisitivos.")
  period=serializer.save(company=membership.company)
  write_audit_event(self.request,membership.company,"vacation_period.created","vacation_period",f"Período aquisitivo criado para {period.employee.full_name}.",period.employee,{"acquisition_start":period.acquisition_start.isoformat(),"acquisition_end":period.acquisition_end.isoformat()},period.id)


class VacationPeriodDetailView(generics.RetrieveUpdateAPIView):
 serializer_class=VacationPeriodSerializer
 permission_classes=[CompanyStaffAccess]
 def get_queryset(self):
  return VacationPeriod.objects.filter(
   company_id=self.kwargs["company_id"],
   company__memberships__user=self.request.user,
   company__memberships__is_active=True,
   company__status=Company.Status.ACTIVE
  ).select_related("employee").prefetch_related("leave_records").distinct()
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  return context
 def perform_update(self,serializer):
  membership=get_object_or_404(
   CompanyMembership.objects.select_related("company"),
   company_id=self.kwargs["company_id"],user=self.request.user,
   is_active=True,company__status=Company.Status.ACTIVE
  )
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode alterar períodos aquisitivos.")
  period=serializer.save()
  write_audit_event(self.request,period.company,"vacation_period.updated","vacation_period",f"Período aquisitivo de {period.employee.full_name} atualizado.",period.employee,{"acquisition_start":period.acquisition_start.isoformat(),"acquisition_end":period.acquisition_end.isoformat()},period.id)


class TimeEntryListCreateView(TenantListCreateView):
 model=TimeEntry
 serializer_class=TimeEntrySerializer
 def get_queryset(self):
  queryset=super().get_queryset().select_related("employee").order_by("-occurred_at","employee__full_name")
  employee_id=self.request.query_params.get("employee")
  day=self.request.query_params.get("date")
  if employee_id:
   queryset=queryset.filter(employee_id=employee_id)
  if day:
   queryset=queryset.filter(occurred_at__date=day)
  return queryset
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  return context
 @transaction.atomic
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode lançar registros de ponto.")
  company=Company.objects.select_for_update().get(pk=membership.company_id)
  occurred_at=serializer.validated_data["occurred_at"]
  employee=Employee.objects.select_for_update().get(pk=serializer.validated_data["employee"].pk,company=company)
  event_type=serializer.validated_data["event_type"]
  validate_time_entry_sequence(employee,occurred_at,event_type)
  local_entry=timezone.localtime(occurred_at) if timezone.is_aware(occurred_at) else occurred_at
  entry_date=local_entry.date()
  closed=AttendanceClosure.objects.filter(company=company,attendance_date=entry_date).exists()
  previous_day=entry_date-timedelta(days=1)
  previous_schedule=employee_schedule_for_day(employee,previous_day)
  belongs_to_previous_shift=bool(previous_schedule and previous_schedule.end_time<=previous_schedule.start_time and local_entry.time()<=previous_schedule.end_time)
  if belongs_to_previous_shift and AttendanceClosure.objects.filter(company=company,attendance_date=previous_day).exists():
   closed=True
  if closed:
   raise ValidationError({"date":"A frequência da data ou do turno já foi fechada. Não é permitido incluir novas marcações."})
  entry=serializer.save(company=company)
  write_audit_event(self.request,company,"time_entry.created","time_entry",f"Marcação de ponto lançada para {employee.full_name}.",employee,{"event_type":entry.event_type,"occurred_at":entry.occurred_at.isoformat()},entry.id)


@api_view(["GET","POST"])
@permission_classes([CompanyStaffAccess])
@parser_classes([MultiPartParser,FormParser])
@throttle_classes([ScopedRateThrottle])
def employee_time_clock(request,company_id):
 # O terminal usa a sessão autenticada da empresa; a matrícula identifica o colaborador.
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente um terminal autorizado pela empresa pode registrar marcações.")
 if request.method=="POST" and not settings.DEBUG and settings.DOCUMENT_STORAGE_BACKEND!="s3":
  return Response({"detail":"O armazenamento privado de fotografias ainda não está configurado. O terminal não pode registrar fotos em armazenamento temporário."},status=503)
 employee_number=str(request.query_params.get("employee_number","") if request.method=="GET" else request.data.get("employee_number","")).strip()
 if request.method=="GET":
  if not employee_number:
   raise ValidationError({"employee_number":"Informe sua matrícula."})
  employee=get_object_or_404(Employee,company=membership.company,employee_number__iexact=employee_number,is_active=True)
  now=timezone.now()
  local_now=timezone.localtime(now)
  closed=AttendanceClosure.objects.filter(company=membership.company,attendance_date=local_now.date()).exists()
  previous_day=local_now.date()-timedelta(days=1)
  previous_schedule=employee_schedule_for_day(employee,previous_day)
  if previous_schedule and previous_schedule.end_time<=previous_schedule.start_time and local_now.time()<=previous_schedule.end_time:
   closed=closed or AttendanceClosure.objects.filter(company=membership.company,attendance_date=previous_day).exists()
  allowed=[]
  if not closed:
   for event_value,event_label in TimeEntry.EventType.choices:
    try:
     validate_time_entry_sequence(employee,now,event_value)
     allowed.append({"value":event_value,"label":event_label})
    except ValidationError:
     pass
  return Response({"employee_name":employee.full_name,"employee_number":employee.employee_number,"allowed_events":allowed})
 event_type=str(request.data.get("event_type","")).strip()
 photo=request.FILES.get("photo")
 if not employee_number:
  raise ValidationError({"employee_number":"Informe sua matrícula."})
 if event_type not in TimeEntry.EventType.values:
  raise ValidationError({"event_type":"Selecione um tipo de marcação válido."})
 if not photo:
  raise ValidationError({"photo":"Tire uma foto para concluir a marcação."})
 if photo.size>5*1024*1024:
  raise ValidationError({"photo":"A foto deve ter no máximo 5 MB."})
 try:
  photo.seek(0)
  image=Image.open(photo)
  if image.format not in ["JPEG","PNG","WEBP"] or image.width*image.height>25000000:
   raise ValidationError({"photo":"A fotografia deve ser JPEG, PNG ou WebP com até 25 megapixels."})
  image.verify()
  photo.seek(0)
 except (UnidentifiedImageError,OSError,ValueError):
  raise ValidationError({"photo":"O arquivo enviado não é uma fotografia válida."})
 with transaction.atomic():
  company=Company.objects.select_for_update().get(pk=membership.company_id,status=Company.Status.ACTIVE)
  matches=Employee.objects.select_for_update().filter(company=company,employee_number__iexact=employee_number,is_active=True)
  if matches.count()!=1:
   raise ValidationError({"employee_number":"Não foi possível localizar um colaborador ativo com essa matrícula."})
  employee=matches.get()
  occurred_at=timezone.now()
  validate_time_entry_sequence(employee,occurred_at,event_type)
  local_entry=timezone.localtime(occurred_at)
  entry_date=local_entry.date()
  closed=AttendanceClosure.objects.filter(company=company,attendance_date=entry_date).exists()
  previous_day=entry_date-timedelta(days=1)
  previous_schedule=employee_schedule_for_day(employee,previous_day)
  belongs_to_previous_shift=bool(previous_schedule and previous_schedule.end_time<=previous_schedule.start_time and local_entry.time()<=previous_schedule.end_time)
  if belongs_to_previous_shift and AttendanceClosure.objects.filter(company=company,attendance_date=previous_day).exists():
   closed=True
  if closed:
   raise ValidationError({"date":"A frequência da data ou do turno já foi fechada. Procure o RH."})
  entry=TimeEntry.objects.create(company=company,employee=employee,event_type=event_type,occurred_at=occurred_at,photo=photo,notes="Marcação realizada no terminal compartilhado.")
  write_audit_event(request,company,"time_entry.terminal_created","time_entry",f"Marcação com fotografia realizada para {employee.full_name}.",employee,{"event_type":entry.event_type,"occurred_at":entry.occurred_at.isoformat(),"photo_attached":True,"terminal":True},entry.id)
 return Response({"id":entry.id,"employee_name":employee.full_name,"employee_number":employee.employee_number,"event_type":entry.event_type,"event_label":entry.get_event_type_display(),"occurred_at":entry.occurred_at,"photo_attached":True,"message":"Marcação registrada com sucesso."},status=201)

employee_time_clock.cls.throttle_scope="time_clock"


@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def employee_time_entry_photo(request,company_id,entry_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Seu perfil não pode consultar fotografias de marcações.")
 entry=get_object_or_404(TimeEntry.objects.select_related("employee"),pk=entry_id,company=membership.company)
 if not entry.photo:
  raise Http404("Fotografia não encontrada.")
 photo_file=entry.photo.open("rb")
 try:
  image=Image.open(photo_file)
  image_format=image.format
  photo_file.seek(0)
 except (UnidentifiedImageError,OSError):
  photo_file.close()
  raise ValidationError({"photo":"A fotografia vinculada a esta marcação não está disponível."})
 content_type={"JPEG":"image/jpeg","PNG":"image/png","WEBP":"image/webp"}.get(image_format)
 if not content_type:
  photo_file.close()
  raise ValidationError({"photo":"Formato de fotografia não permitido."})
 write_audit_event(request,membership.company,"time_entry.photo_viewed","time_entry","Fotografia de marcação consultada pelo RH.",entry.employee,{"event_type":entry.event_type},entry.id)
 response=FileResponse(photo_file,content_type=content_type)
 response["Content-Disposition"]='inline; filename="comprovante-ponto"'
 response["Cache-Control"]="private, no-store, max-age=0"
 response["X-Content-Type-Options"]="nosniff"
 return response


@api_view(["GET","POST"])
@permission_classes([CompanyStaffAccess])
def attendance_daily_summary(request,company_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if request.method=="POST":
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode fechar a frequência.")
  raw_date=request.data.get("date")
  try: target_date=date.fromisoformat(raw_date) if raw_date else timezone.localdate()
  except (TypeError,ValueError): raise ValidationError({"date":"Informe uma data válida no formato AAAA-MM-DD."})
  closure,created=AttendanceClosure.objects.get_or_create(company=membership.company,attendance_date=target_date,defaults={"closed_by":request.user,"notes":request.data.get("notes","")})
  if created: write_audit_event(request,membership.company,"attendance.closed","attendance",f"Frequência de {target_date.strftime('%d/%m/%Y')} fechada.",metadata={"date":target_date.isoformat()},entity_id=closure.id)
  return Response({"closed":True,"already_closed":not created,"date":target_date.isoformat(),"closed_at":closure.closed_at,"closed_by":closure.closed_by.get_full_name() or closure.closed_by.get_username()})
 raw_date=request.query_params.get("date")
 try: target_date=date.fromisoformat(raw_date) if raw_date else timezone.localdate()
 except (TypeError,ValueError): raise ValidationError({"date":"Informe uma data válida no formato AAAA-MM-DD."})
 closure=AttendanceClosure.objects.filter(company=membership.company,attendance_date=target_date).select_related("closed_by").first()
 employees=Employee.objects.filter(company=membership.company,is_active=True).select_related("work_schedule").order_by("full_name")
 all_entries=TimeEntry.objects.filter(company=membership.company,employee__is_active=True,occurred_at__date__gte=target_date,occurred_at__date__lte=target_date+timedelta(days=1)).select_related("employee").order_by("employee_id","occurred_at","id")
 grouped={}
 for entry in all_entries:
  local_entry=timezone.localtime(entry.occurred_at) if timezone.is_aware(entry.occurred_at) else entry.occurred_at
  grouped.setdefault(entry.employee_id,[]).append((entry,local_entry))
 rows=[]
 for employee in employees:
  schedule=employee_schedule_for_day(employee,target_date)
  overnight=bool(schedule and schedule.end_time<=schedule.start_time)
  entries=[]
  for entry,local_entry in grouped.get(employee.id,[]):
   if local_entry.date()==target_date:
    entries.append(entry)
   elif overnight and local_entry.date()==target_date+timedelta(days=1) and local_entry.time()<=schedule.end_time:
    entries.append(entry)
  start=None
  worked=0
  first_in=None
  incomplete=False
  in_break=False
  for entry in entries:
   if entry.event_type=="clock_in":
    if start is None: start=entry.occurred_at
    in_break=False
    if first_in is None: first_in=entry.occurred_at
   elif entry.event_type=="break_start":
    if start is not None:
     worked+=max(0,int((entry.occurred_at-start).total_seconds()//60))
     start=None
    in_break=True
   elif entry.event_type=="break_end":
    if start is None: start=entry.occurred_at
    in_break=False
   elif entry.event_type=="clock_out":
    if start is not None:
     worked+=max(0,int((entry.occurred_at-start).total_seconds()//60))
     start=None
    in_break=False
  incomplete=start is not None or in_break
  scheduled=employee_is_scheduled(employee,target_date)
  start_time,daily_minutes,tolerance=employee_schedule_values(employee,target_date)
  delay=0
  if first_in and scheduled:
   local_in=timezone.localtime(first_in) if timezone.is_aware(first_in) else first_in
   expected=datetime.combine(target_date,start_time)
   actual=datetime.combine(target_date,local_in.time())
   delay=max(0,int((actual-expected).total_seconds()//60)-tolerance)
  target=daily_minutes if scheduled else 0
  status="Incompleto" if incomplete else ("Folga programada" if not scheduled and not entries else ("Sem marcações" if not entries else "Apurado"))
  rows.append({"employee":employee.id,"employee_name":employee.full_name,"employee_number":employee.employee_number,"events":[{"id":e.id,"event_type":e.event_type,"occurred_at":e.occurred_at,"notes":e.notes} for e in entries],"worked_minutes":worked,"expected_minutes":target,"delay_minutes":delay,"overtime_minutes":max(0,worked-target) if scheduled else worked,"incomplete":incomplete,"status":status,"scheduled":scheduled})
 return Response({"date":target_date.isoformat(),"closed":bool(closure),"closed_at":closure.closed_at if closure else None,"closed_by":(closure.closed_by.get_full_name() or closure.closed_by.get_username()) if closure else None,"employees":rows})




def record_employee_schedule(employee,user):
 previous=EmployeeScheduleAssignment.objects.filter(employee=employee,effective_to__isnull=True).order_by("-effective_from").first()
 # Primeira escala começa na admissão; alterações posteriores valem a partir da data atual.
 effective_from=(employee.hire_date or timezone.localdate()) if previous is None else timezone.localdate()
 cycle_anchor=employee.schedule_cycle_anchor
 if employee.work_schedule and employee.work_schedule.schedule_type=="12x36" and not cycle_anchor:
  cycle_anchor=employee.hire_date
  employee.schedule_cycle_anchor=cycle_anchor
  employee.save(update_fields=["schedule_cycle_anchor","updated_at"])
 if previous and previous.effective_from==effective_from:
  previous.schedule=employee.work_schedule
  previous.cycle_anchor=cycle_anchor
  previous.assigned_by=user
  previous.save(update_fields=["schedule","cycle_anchor","assigned_by"])
  return previous
 if previous and previous.schedule_id==employee.work_schedule_id and previous.cycle_anchor==cycle_anchor:
  return previous
 if previous:
  previous.effective_to=effective_from-timedelta(days=1)
  previous.save(update_fields=["effective_to"])
 return EmployeeScheduleAssignment.objects.create(employee=employee,schedule=employee.work_schedule,effective_from=effective_from,cycle_anchor=cycle_anchor,assigned_by=user)


class EmployeeScheduleHistoryView(generics.ListAPIView):
 serializer_class=EmployeeScheduleAssignmentSerializer
 permission_classes=[CompanyStaffAccess]
 def get_queryset(self):
  return EmployeeScheduleAssignment.objects.filter(employee_id=self.kwargs["employee_id"],employee__company_id=self.kwargs["company_id"],employee__company__memberships__user=self.request.user,employee__company__memberships__is_active=True,employee__company__status=Company.Status.ACTIVE).select_related("schedule","assigned_by").distinct()


class WorkScheduleListCreateView(TenantListCreateView):
 model=WorkSchedule
 serializer_class=WorkScheduleSerializer
 def get_queryset(self):
  return super().get_queryset().order_by("name")
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode cadastrar escalas.")
  schedule=serializer.save(company=membership.company)
  write_audit_event(self.request,membership.company,"schedule.created","work_schedule",f"Escala {schedule.name} cadastrada.",metadata={"schedule_type":schedule.schedule_type},entity_id=schedule.id)


def schedule_assignment_for_day(employee,day):
 return EmployeeScheduleAssignment.objects.filter(employee=employee,effective_from__lte=day).filter(models.Q(effective_to__isnull=True)|models.Q(effective_to__gte=day)).select_related("schedule").order_by("-effective_from").first()


def employee_schedule_for_day(employee,day):
 assignment=schedule_assignment_for_day(employee,day)
 return assignment.schedule if assignment else employee.work_schedule


def employee_is_scheduled(employee,day):
 schedule=employee_schedule_for_day(employee,day)
 if not schedule:
  return day.weekday()<5
 if schedule.schedule_type=="12x36":
  assignment=schedule_assignment_for_day(employee,day)
  anchor=assignment.cycle_anchor if assignment else employee.schedule_cycle_anchor
  if not anchor: return False
  cycle=max(1,schedule.cycle_work_days+schedule.cycle_rest_days)
  offset=(day-anchor).days % cycle
  return offset<schedule.cycle_work_days
 weekdays=schedule.weekdays or [0,1,2,3,4]
 return day.weekday() in weekdays


def employee_schedule_values(employee,day=None):
 schedule=employee_schedule_for_day(employee,day) if day else employee.work_schedule
 if not schedule:
  return employee.work_start_time,employee.daily_work_minutes,employee.tolerance_minutes
 return schedule.start_time,schedule.daily_work_minutes,schedule.tolerance_minutes

def validate_time_entry_sequence(employee,occurred_at,event_type):
 local_entry=timezone.localtime(occurred_at) if timezone.is_aware(occurred_at) else occurred_at
 schedule=employee_schedule_for_day(employee,local_entry.date())
 shift_day=local_entry.date()
 if schedule and schedule.end_time<=schedule.start_time and local_entry.time()<=schedule.end_time:
  shift_day-=timedelta(days=1)
 tz=timezone.get_current_timezone()
 range_start=timezone.make_aware(datetime.combine(shift_day,datetime.min.time()),tz)
 range_end=timezone.make_aware(datetime.combine(shift_day+timedelta(days=2),datetime.min.time()),tz)
 existing=TimeEntry.objects.filter(employee=employee,occurred_at__gte=range_start,occurred_at__lt=range_end).order_by("occurred_at","id")
 timeline=[]
 for item in existing:
  local_item=timezone.localtime(item.occurred_at) if timezone.is_aware(item.occurred_at) else item.occurred_at
  item_day=local_item.date()
  item_schedule=employee_schedule_for_day(employee,item_day)
  if item_schedule and item_schedule.end_time<=item_schedule.start_time and local_item.time()<=item_schedule.end_time:
   item_day-=timedelta(days=1)
  if item_day==shift_day:
   timeline.append((item.occurred_at,item.event_type))
 if any(at==occurred_at for at,_ in timeline):
  raise ValidationError({"occurred_at":"Já existe uma marcação neste mesmo instante para o colaborador."})
 timeline.append((occurred_at,event_type))
 timeline.sort(key=lambda item:item[0])
 state="outside"
 for _,kind in timeline:
  if kind=="clock_in":
   if state!="outside":
    raise ValidationError({"event_type":"Já existe uma jornada aberta. Registre o intervalo ou a saída antes de uma nova entrada."})
   state="working"
  elif kind=="break_start":
   if state!="working":
    raise ValidationError({"event_type":"O início do intervalo só pode ocorrer após uma entrada e antes da saída."})
   state="break"
  elif kind=="break_end":
   if state!="break":
    raise ValidationError({"event_type":"O fim do intervalo precisa corresponder a um intervalo iniciado."})
   state="working"
  elif kind=="clock_out":
   if state!="working":
    raise ValidationError({"event_type":"A saída exige uma entrada ativa e não pode ocorrer durante o intervalo."})
   state="outside"

class TimeBankAdjustmentListCreateView(TenantListCreateView):
 model=TimeBankAdjustment
 serializer_class=TimeBankAdjustmentSerializer
 def get_queryset(self):
  queryset=super().get_queryset().select_related("employee","created_by")
  month=self.request.query_params.get("month")
  if month:
   try: year,month_number=[int(part) for part in month.split("-")]
   except (ValueError,AttributeError): raise ValidationError({"month":"Use o formato AAAA-MM."})
   if month_number<1 or month_number>12: raise ValidationError({"month":"Mês inválido."})
   queryset=queryset.filter(adjustment_date__year=year,adjustment_date__month=month_number)
  return queryset
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  return context
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode ajustar o banco de horas.")
  adjustment=serializer.save(company=membership.company,created_by=self.request.user)
  write_audit_event(self.request,membership.company,"time_bank.adjusted","time_bank",f"Banco de horas ajustado para {adjustment.employee.full_name}.",adjustment.employee,{"date":adjustment.adjustment_date.isoformat(),"minutes":adjustment.minutes,"reason":adjustment.reason},adjustment.id)


@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def employee_attendance_monthly_detail(request,company_id,employee_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 employee=get_object_or_404(Employee.objects.filter(company=membership.company).select_related("work_schedule"),pk=employee_id)
 raw_month=request.query_params.get("month")
 try:
  year,month_number=[int(part) for part in raw_month.split("-")] if raw_month else [timezone.localdate().year,timezone.localdate().month]
  if month_number<1 or month_number>12: raise ValueError()
  month_start=date(year,month_number,1)
  month_end=date(year+1,1,1) if month_number==12 else date(year,month_number+1,1)
 except (ValueError,AttributeError):
  raise ValidationError({"month":"Informe um mês válido no formato AAAA-MM."})
 entries=TimeEntry.objects.filter(company=membership.company,employee=employee,occurred_at__date__gte=month_start-timedelta(days=1),occurred_at__date__lte=month_end).order_by("occurred_at","id")
 grouped={}
 for entry in entries:
  local_entry=timezone.localtime(entry.occurred_at) if timezone.is_aware(entry.occurred_at) else entry.occurred_at
  shift_day=local_entry.date()
  previous_day=shift_day-timedelta(days=1)
  previous_schedule=employee_schedule_for_day(employee,previous_day)
  if previous_schedule and previous_schedule.end_time<=previous_schedule.start_time and local_entry.time()<=previous_schedule.end_time:
   shift_day=previous_day
  grouped.setdefault(shift_day,[]).append((entry,local_entry))
 adjustments={}
 for item in TimeBankAdjustment.objects.filter(company=membership.company,employee=employee,adjustment_date__gte=month_start,adjustment_date__lt=month_end):
  adjustments[item.adjustment_date]=adjustments.get(item.adjustment_date,0)+item.minutes
 closures=set(AttendanceClosure.objects.filter(company=membership.company,attendance_date__gte=month_start,attendance_date__lt=month_end).values_list("attendance_date",flat=True))
 days=[]
 totals={"complete_days":0,"incomplete_days":0,"worked_minutes":0,"expected_minutes":0,"delay_minutes":0,"overtime_minutes":0,"adjustment_minutes":0}
 current=month_start
 while current<month_end:
  day_entries=grouped.get(current,[])
  schedule=employee_schedule_for_day(employee,current)
  scheduled=employee_is_scheduled(employee,current)
  start_time,daily_minutes,tolerance=employee_schedule_values(employee,current)
  worked=0
  start=None
  in_break=False
  saw_in=False
  saw_out=False
  invalid=False
  first_clock_in=None
  event_values=[]
  first_by_type={}
  for entry,local_entry in day_entries:
   event_values.append({"id":entry.id,"event_type":entry.event_type,"occurred_at":entry.occurred_at,"local_time":local_entry.strftime("%H:%M"),"notes":entry.notes})
   first_by_type.setdefault(entry.event_type,local_entry.strftime("%H:%M"))
   if entry.event_type=="clock_in":
    if start is not None: invalid=True
    start=entry.occurred_at
    in_break=False
    saw_in=True
    if first_clock_in is None: first_clock_in=local_entry
   elif entry.event_type=="break_start":
    if start is None: invalid=True
    else:
     worked+=max(0,int((entry.occurred_at-start).total_seconds()//60))
     start=None
    in_break=True
   elif entry.event_type=="break_end":
    if start is not None or not in_break: invalid=True
    else: start=entry.occurred_at
    in_break=False
   elif entry.event_type=="clock_out":
    if start is None: invalid=True
    else:
     worked+=max(0,int((entry.occurred_at-start).total_seconds()//60))
     start=None
    in_break=False
    saw_out=True
  complete=bool(saw_in and saw_out and start is None and not in_break and not invalid)
  incomplete=bool(day_entries) and not complete
  adjustment=adjustments.get(current,0)
  expected=daily_minutes if scheduled and complete else 0
  delay=0
  overtime=0
  if complete:
   totals["complete_days"]+=1
   totals["worked_minutes"]+=worked
   totals["expected_minutes"]+=expected
   if scheduled and first_clock_in:
    expected_start=datetime.combine(current,start_time)
    actual_start=datetime.combine(current,first_clock_in.time())
    delay=max(0,int((actual_start-expected_start).total_seconds()//60)-tolerance)
    overtime=max(0,worked-daily_minutes)
   elif not scheduled:
    overtime=worked
   totals["delay_minutes"]+=delay
   totals["overtime_minutes"]+=overtime
  elif incomplete:
   totals["incomplete_days"]+=1
  totals["adjustment_minutes"]+=adjustment
  if not day_entries and not scheduled:
   status="Folga programada"
  elif not day_entries:
   status="Sem marcações"
  elif incomplete:
   status="Incompleto"
  else:
   status="Completo"
  days.append({"date":current.isoformat(),"schedule_name":schedule.name if schedule else "Jornada padrão","scheduled":scheduled,"scheduled_minutes":daily_minutes if scheduled else 0,"status":status,"events":event_values,"clock_in":first_by_type.get("clock_in"),"break_start":first_by_type.get("break_start"),"break_end":first_by_type.get("break_end"),"clock_out":first_by_type.get("clock_out"),"worked_minutes":worked if complete else 0,"expected_minutes":expected,"delay_minutes":delay,"overtime_minutes":overtime,"adjustment_minutes":adjustment,"bank_balance_minutes":(worked-expected if complete else 0)+adjustment,"closed":current in closures})
  current+=timedelta(days=1)
 totals["calculated_balance_minutes"]=totals["worked_minutes"]-totals["expected_minutes"]
 totals["bank_balance_minutes"]=totals["calculated_balance_minutes"]+totals["adjustment_minutes"]
 return Response({"month":month_start.strftime("%Y-%m"),"employee":{"id":employee.id,"name":employee.full_name,"employee_number":employee.employee_number},"totals":totals,"days":days,"calculation_note":"A apuração considera apenas dias com marcações completas. Dias sem marcação não são presumidos como falta; marcações de turnos noturnos são vinculadas à data de início do turno."})

@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def attendance_monthly_summary(request,company_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 raw_month=request.query_params.get("month")
 try:
  year,month_number=[int(part) for part in raw_month.split("-")] if raw_month else [timezone.localdate().year,timezone.localdate().month]
  if month_number<1 or month_number>12: raise ValueError()
  month_start=date(year,month_number,1)
  month_end=date(year+1,1,1) if month_number==12 else date(year,month_number+1,1)
 except (ValueError,AttributeError):
  raise ValidationError({"month":"Informe um mês válido no formato AAAA-MM."})
 employees=Employee.objects.filter(company=membership.company).select_related("work_schedule").order_by("full_name")
 entries=TimeEntry.objects.filter(company=membership.company,occurred_at__date__gte=month_start-timedelta(days=1),occurred_at__date__lte=month_end).select_related("employee").order_by("employee_id","occurred_at","id")
 grouped={}
 for entry in entries:
  entry_local=timezone.localtime(entry.occurred_at) if timezone.is_aware(entry.occurred_at) else entry.occurred_at
  shift_day=entry_local.date()
  previous_day=shift_day-timedelta(days=1)
  schedule=employee_schedule_for_day(entry.employee,previous_day)
  if schedule and schedule.end_time<=schedule.start_time and entry_local.time()<=schedule.end_time:
   shift_day=previous_day
  grouped.setdefault((entry.employee_id,shift_day),[]).append(entry)
 adjustments=TimeBankAdjustment.objects.filter(company=membership.company,adjustment_date__gte=month_start,adjustment_date__lt=month_end)
 adjustment_totals={}
 for item in adjustments:
  adjustment_totals[item.employee_id]=adjustment_totals.get(item.employee_id,0)+item.minutes
 rows=[]
 for employee in employees:
  actual=0
  expected=0
  delay_total=0
  overtime_total=0
  complete_days=0
  incomplete_days=0
  for (employee_id,day),day_entries in grouped.items():
   if employee_id!=employee.id or day<month_start or day>=month_end: continue
   worked=0
   start=None
   in_break=False
   saw_in=False
   saw_out=False
   invalid=False
   for entry in day_entries:
    if entry.event_type=="clock_in":
     if start is not None: invalid=True
     start=entry.occurred_at
     in_break=False
     saw_in=True
    elif entry.event_type=="break_start":
     if start is None: invalid=True
     else:
      worked+=max(0,int((entry.occurred_at-start).total_seconds()//60))
      start=None
     in_break=True
    elif entry.event_type=="break_end":
     if start is not None or not in_break: invalid=True
     else: start=entry.occurred_at
     in_break=False
    elif entry.event_type=="clock_out":
     if start is None: invalid=True
     else:
      worked+=max(0,int((entry.occurred_at-start).total_seconds()//60))
      start=None
     in_break=False
     saw_out=True
   if saw_in and saw_out and start is None and not in_break and not invalid:
    actual+=worked
    scheduled=employee_is_scheduled(employee,day)
    start_time,daily_minutes,tolerance=employee_schedule_values(employee,day)
    if scheduled:
     expected+=daily_minutes
     first_clock_in=next((item for item in day_entries if item.event_type=="clock_in"),None)
     if first_clock_in:
      local_in=timezone.localtime(first_clock_in.occurred_at) if timezone.is_aware(first_clock_in.occurred_at) else first_clock_in.occurred_at
      expected_start=datetime.combine(day,start_time)
      actual_start=datetime.combine(day,local_in.time())
      delay_total+=max(0,int((actual_start-expected_start).total_seconds()//60)-tolerance)
     overtime_total+=max(0,worked-daily_minutes)
    else:
     overtime_total+=worked
    complete_days+=1
   else:
    incomplete_days+=1
  adjustment=adjustment_totals.get(employee.id,0)
  rows.append({"employee":employee.id,"employee_name":employee.full_name,"employee_number":employee.employee_number,"complete_days":complete_days,"incomplete_days":incomplete_days,"worked_minutes":actual,"expected_minutes":expected,"delay_minutes":delay_total,"overtime_minutes":overtime_total,"calculated_balance_minutes":actual-expected,"adjustment_minutes":adjustment,"bank_balance_minutes":actual-expected+adjustment})
 return Response({"month":month_start.strftime("%Y-%m"),"employees":rows,"calculation_note":"O saldo automático considera somente dias com marcações completas. Dias sem marcação não são presumidos como falta; ajustes manuais exigem justificativa."})


@api_view(["GET","POST"])
@permission_classes([CompanyStaffAccess])
def employee_attendance_monthly_review(request,company_id,employee_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 employee=get_object_or_404(Employee,pk=employee_id,company=membership.company)
 raw_month=request.query_params.get("month") or request.data.get("month")
 try:
  year,month_number=[int(part) for part in raw_month.split("-")]
  if month_number<1 or month_number>12: raise ValueError()
  month_start=date(year,month_number,1)
 except (ValueError,AttributeError):
  raise ValidationError({"month":"Informe a competência no formato AAAA-MM."})
 review=AttendanceReview.objects.filter(company=membership.company,employee=employee,month=month_start).select_related("reviewed_by").first()
 if request.method=="GET":
  if not review:
   return Response({"reviewed":False,"month":month_start.strftime("%Y-%m")})
  return Response({"reviewed":True,"month":month_start.strftime("%Y-%m"),"reviewed_at":review.reviewed_at,"reviewed_by":review.reviewed_by.get_full_name() or review.reviewed_by.get_username(),"notes":review.notes})
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente o RH, administradores ou proprietários podem confirmar a conferência.")
 with transaction.atomic():
  review,created=AttendanceReview.objects.get_or_create(
   company=membership.company,employee=employee,month=month_start,
   defaults={"reviewed_by":request.user,"notes":str(request.data.get("notes",""))[:500]}
  )
  review=AttendanceReview.objects.select_related("reviewed_by").get(pk=review.pk)
  if created: write_audit_event(request,membership.company,"attendance.reviewed","attendance_review",f"Espelho de {employee.full_name} conferido pelo RH ({month_start:%m/%Y}).",employee,{"month":month_start.strftime("%Y-%m")},review.id)
 return Response({"reviewed":True,"already_reviewed":not created,"month":month_start.strftime("%Y-%m"),"reviewed_at":review.reviewed_at,"reviewed_by":review.reviewed_by.get_full_name() or review.reviewed_by.get_username(),"notes":review.notes},status=200 if not created else 201)


@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def company_audit_events(request,company_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem consultar a auditoria.")
 queryset=AuditEvent.objects.filter(company=membership.company).select_related("actor","employee")
 action=request.query_params.get("action")
 start=request.query_params.get("start")
 end=request.query_params.get("end")
 search=request.query_params.get("search","").strip()
 if action: queryset=queryset.filter(action=action)
 if start: queryset=queryset.filter(created_at__date__gte=start)
 if end: queryset=queryset.filter(created_at__date__lte=end)
 if search: queryset=queryset.filter(models.Q(description__icontains=search)|models.Q(actor__first_name__icontains=search)|models.Q(actor__last_name__icontains=search)|models.Q(employee__full_name__icontains=search)|models.Q(entity_type__icontains=search))
 total=queryset.count()
 return Response({"count":total,"limit":200,"results":[{"id":event.id,"action":event.action,"entity_type":event.entity_type,"entity_id":event.entity_id,"description":event.description,"employee_name":event.employee.full_name if event.employee else None,"actor_name":event.actor.get_full_name() or event.actor.get_username(),"created_at":event.created_at,"ip_address":event.ip_address,"metadata":event.metadata} for event in queryset[:200]]})


def sync_hr_notification(company,category,unique_key,title,message,target_date=None,employee=None):
 notification=HRNotification.objects.filter(company=company,unique_key=unique_key).first()
 if notification:
  was_inactive=not notification.is_active
  notification.category=category
  notification.title=title
  notification.message=message
  notification.target_date=target_date
  notification.employee=employee
  notification.is_active=True
  if was_inactive: notification.is_read=False
  notification.save(update_fields=["category","title","message","target_date","employee","is_active","is_read","updated_at"])
  return notification
 return HRNotification.objects.create(company=company,category=category,unique_key=unique_key,title=title,message=message,target_date=target_date,employee=employee)


@api_view(["GET","POST","DELETE"])
@permission_classes([CompanyStaffAccess])
def company_hr_notifications(request,company_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem acessar as notificações.")
 company=membership.company
 if request.method=="DELETE":
  notification_id=request.query_params.get("id") or request.data.get("id")
  if not notification_id:
   raise ValidationError({"id":"Informe a notificação que deseja excluir."})
  notification=get_object_or_404(HRNotification,company=company,pk=notification_id,is_active=True)
  notification.is_active=False
  notification.save(update_fields=["is_active","updated_at"])
  return Response({"deleted":True})
 if request.method=="POST":
  notification_id=request.data.get("id")
  if request.data.get("mark_all"):
   HRNotification.objects.filter(company=company,is_active=True,is_read=False).update(is_read=True)
  elif notification_id:
   notification=get_object_or_404(HRNotification,company=company,pk=notification_id,is_active=True)
   notification.is_read=True
   notification.save(update_fields=["is_read","updated_at"])
  else:
   raise ValidationError({"id":"Informe o aviso ou utilize mark_all para marcar todos como lidos."})
  return Response({"updated":True})
 with transaction.atomic():
  refresh_company_hr_notifications(company)
 active=HRNotification.objects.filter(company=company,is_active=True).select_related("employee").order_by("is_read","target_date","-created_at")
 total_unread=active.filter(is_read=False).count()
 results=[{"id":item.id,"category":item.category,"title":item.title,"message":item.message,"employee_name":item.employee.full_name if item.employee else None,"target_date":item.target_date,"is_read":item.is_read,"created_at":item.created_at} for item in active[:100]]
 return Response({"count":active.count(),"unread_count":total_unread,"limit":100,"results":results})


class EmployeeDocumentListCreateView(generics.ListCreateAPIView):
 serializer_class=EmployeeDocumentSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Somente RH, administradores e proprietários podem acessar documentos dos colaboradores.")
  queryset=EmployeeDocument.objects.filter(company=membership.company).select_related("employee","uploaded_by")
  employee_id=self.request.query_params.get("employee")
  if employee_id: queryset=queryset.filter(employee_id=employee_id)
  category=self.request.query_params.get("category")
  if category: queryset=queryset.filter(category=category)
  return queryset
 def get_serializer_context(self):
  context=super().get_serializer_context(); context["company_id"]=self.kwargs["company_id"]; return context
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Seu perfil não pode enviar documentos.")
  serializer.save(company=membership.company,uploaded_by=self.request.user)
  document=serializer.instance
  write_audit_event(self.request,membership.company,"document_uploaded","employee_document",f"Documento enviado: {document.title}",employee=document.employee,entity_id=document.id,metadata={"category":document.category,"file_size":document.file_size})

class EmployeeDocumentDetailView(generics.RetrieveUpdateDestroyAPIView):
 serializer_class=EmployeeDocumentSerializer
 permission_classes=[CompanyStaffAccess]
 http_method_names=["get","patch","delete","head","options"]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Somente RH, administradores e proprietários podem acessar documentos.")
  return EmployeeDocument.objects.filter(company=membership.company).select_related("employee","uploaded_by")
 def get_serializer_context(self):
  context=super().get_serializer_context(); context["company_id"]=self.kwargs["company_id"]; return context
 def perform_update(self,serializer):
  if serializer.instance.separation_id and EmployeeSeparationSignature.objects.filter(separation_id=serializer.instance.separation_id).exists(): raise ValidationError({"signature":"Documento vinculado a relatório assinado não pode ser alterado."})
  serializer.save()
 def perform_destroy(self,instance):
  membership=self.get_membership()
  if instance.separation_id and EmployeeSeparationSignature.objects.filter(separation_id=instance.separation_id).exists(): raise ValidationError({"signature":"Documento vinculado a relatório assinado não pode ser removido."})
  write_audit_event(self.request,membership.company,"document_deleted","employee_document",f"Documento removido: {instance.title}",employee=instance.employee,entity_id=instance.id)
  instance.file.delete(save=False)
  instance.delete()

@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def employee_document_download(request,company_id,document_id):
 membership=get_object_or_404(CompanyMembership,company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem baixar documentos.")
 document=get_object_or_404(EmployeeDocument,company=membership.company,pk=document_id)
 if not document.file or not document.file.storage.exists(document.file.name):
  raise ValidationError({"file":"Arquivo não encontrado no armazenamento."})
 response=FileResponse(document.file.open("rb"),as_attachment=True,filename=document.original_filename)
 response["X-Content-Type-Options"]="nosniff"
 return response



class EmployeeAdmissionListCreateView(generics.ListCreateAPIView):
 serializer_class=EmployeeAdmissionSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Somente RH, administradores e proprietários podem gerenciar admissões.")
  return EmployeeAdmission.objects.filter(company=membership.company).select_related("department","unit","employee")
 def get_serializer_context(self):
  context=super().get_serializer_context(); context["company_id"]=self.kwargs["company_id"]; return context
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Seu perfil não pode abrir admissões.")
  admission=serializer.save(company=membership.company,created_by=self.request.user)
  admission.status=EmployeeAdmission.Status.PENDING if admission.required_documents else EmployeeAdmission.Status.READY
  admission.save(update_fields=["status","updated_at"])
  write_audit_event(self.request,membership.company,"admission.created","employee_admission",f"Admissão iniciada para {admission.full_name}.",entity_id=admission.id)

class EmployeeAdmissionDetailView(generics.RetrieveUpdateAPIView):
 serializer_class=EmployeeAdmissionSerializer
 permission_classes=[CompanyStaffAccess]
 http_method_names=["get","patch","head","options"]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Somente RH, administradores e proprietários podem gerenciar admissões.")
  return EmployeeAdmission.objects.filter(company=membership.company).select_related("department","unit","employee")
 def get_serializer_context(self):
  context=super().get_serializer_context(); context["company_id"]=self.kwargs["company_id"]; return context
 def perform_update(self,serializer):
  admission=self.get_object()
  if admission.status in [EmployeeAdmission.Status.COMPLETED,EmployeeAdmission.Status.CANCELLED]:
   raise ValidationError({"status":"Esta admissão já foi encerrada e não pode ser editada."})
  admission=serializer.save()
  admission.status=EmployeeAdmission.Status.PENDING if admission.required_documents else EmployeeAdmission.Status.READY
  admission.save(update_fields=["status","updated_at"])

@api_view(["POST"])
@permission_classes([CompanyStaffAccess])
def finalize_employee_admission(request,company_id,admission_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Somente RH, administradores e proprietários podem concluir admissões.")
 with transaction.atomic():
  company=Company.objects.select_for_update().get(pk=membership.company_id)
  admission=get_object_or_404(EmployeeAdmission.objects.select_for_update(),pk=admission_id,company=company)
  if admission.status==EmployeeAdmission.Status.COMPLETED and admission.employee_id:
   return Response({"completed":True,"employee_id":admission.employee_id,"message":"Esta admissão já foi concluída."})
  if admission.status==EmployeeAdmission.Status.CANCELLED: raise ValidationError({"status":"Não é possível concluir uma admissão cancelada."})
  missing=[]
  for field,label in [("employee_number","Matrícula"),("job_title","Cargo"),("planned_hire_date","Data de admissão")]:
   if not getattr(admission,field): missing.append(label)
  if admission.required_documents:
   missing_docs=admission.required_documents
   raise ValidationError({"required_documents":"Confirme o recebimento dos documentos pendentes antes de concluir: "+", ".join(missing_docs)})
  if missing: raise ValidationError({"required_fields":"Preencha os campos obrigatórios: "+", ".join(missing)})
  if Employee.objects.filter(company=company,employee_number=admission.employee_number).exists():
   raise ValidationError({"employee_number":"Já existe colaborador com esta matrícula."})
  if Employee.objects.filter(company=company,is_active=True).count()>=company.active_employee_limit:
   raise ValidationError({"limit":f"O plano {company.plan_code.upper()} permite até {company.active_employee_limit} colaboradores ativos."})
  if admission.cpf and Employee.objects.filter(company=company,cpf=admission.cpf).exists():
   raise ValidationError({"cpf":"Já existe colaborador com este CPF nesta empresa."})
  employee=Employee.objects.create(company=company,employee_number=admission.employee_number,full_name=admission.full_name,cpf=admission.cpf,email=admission.email,job_title=admission.job_title,department=admission.department,unit=admission.unit,birth_date=admission.birth_date,hire_date=admission.planned_hire_date,weekly_hours=admission.weekly_hours,is_active=True)
  record_employee_schedule(employee,request.user)
  admission.employee=employee
  admission.status=EmployeeAdmission.Status.COMPLETED
  admission.completed_at=timezone.now()
  admission.save(update_fields=["employee","status","completed_at","updated_at"])
  EmployeeDocument.objects.filter(company=company,admission=admission,employee__isnull=True).update(employee=employee)
  write_audit_event(request,company,"admission.completed","employee_admission",f"Admissão concluída: {employee.full_name}.",employee,{"admission_id":admission.id},admission.id)
 return Response({"completed":True,"employee_id":employee.id,"message":"Admissão concluída e colaborador cadastrado."},status=201)


class EmployeeAdmissionDocumentListCreateView(generics.ListCreateAPIView):
 serializer_class=EmployeeDocumentSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_admission(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Somente RH, administradores e proprietários podem gerenciar documentos de admissão.")
  return get_object_or_404(EmployeeAdmission,company=membership.company,pk=self.kwargs["admission_id"])
 def get_queryset(self):
  admission=self.get_admission()
  return EmployeeDocument.objects.filter(company=admission.company,admission=admission).select_related("employee","admission","uploaded_by")
 def get_serializer_context(self):
  context=super().get_serializer_context(); context["company_id"]=self.kwargs["company_id"]; context["admission"]=self.get_admission(); return context
 def perform_create(self,serializer):
  admission=self.get_admission()
  if admission.status in [EmployeeAdmission.Status.COMPLETED,EmployeeAdmission.Status.CANCELLED]:
   raise ValidationError({"admission":"Não é possível anexar documentos a um processo encerrado."})
  document=serializer.save(company=admission.company,admission=admission,uploaded_by=self.request.user)
  requirement=document.category
  if requirement in admission.required_documents:
   admission.required_documents=[item for item in admission.required_documents if item!=requirement]
   admission.status=EmployeeAdmission.Status.PENDING if admission.required_documents else EmployeeAdmission.Status.READY
   admission.save(update_fields=["required_documents","status","updated_at"])
  write_audit_event(self.request,admission.company,"admission.document_uploaded","employee_admission",f"Documento anexado à admissão de {admission.full_name}: {document.title}.",entity_id=admission.id,metadata={"document_id":document.id,"category":document.category,"file_size":document.file_size})


@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def employee_admission_history(request,company_id,admission_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem consultar o histórico da admissão.")
 admission=get_object_or_404(EmployeeAdmission,company=membership.company,pk=admission_id)
 events=AuditEvent.objects.filter(company=membership.company,entity_type="employee_admission",entity_id=str(admission.id)).select_related("actor").order_by("-created_at","-id")
 return Response([{"id":event.id,"action":event.action,"description":event.description,"actor_name":event.actor.get_full_name() or event.actor.get_username(),"created_at":event.created_at,"metadata":event.metadata} for event in events[:100]])


class EmployeeSeparationListCreateView(generics.ListCreateAPIView):
 serializer_class=EmployeeSeparationSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Somente RH, administradores e proprietários podem gerenciar desligamentos.")
  return EmployeeSeparation.objects.filter(company=membership.company).select_related("employee","responsible")
 def get_serializer_context(self):
  context=super().get_serializer_context(); context["company_id"]=self.kwargs["company_id"]; return context
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Seu perfil não pode abrir desligamentos.")
  employee=serializer.validated_data["employee"]
  if EmployeeSeparation.objects.filter(company=membership.company,employee=employee,status__in=["draft","pending","in_review"]).exists():
   raise ValidationError({"employee":"Já existe um processo de desligamento em aberto para este colaborador."})
  item=serializer.save(company=membership.company,responsible=self.request.user,homologation_checklist=[{"key":"documents","label":"Documentos rescisórios conferidos","done":False},{"key":"financial","label":"Pendências financeiras conferidas","done":False},{"key":"benefits","label":"Benefícios encerrados ou ajustados","done":False}])
  write_audit_event(self.request,membership.company,"separation.created","employee_separation",f"Desligamento iniciado para {employee.full_name}.",employee,{"reason":item.reason},item.id)

class EmployeeSeparationDetailView(generics.RetrieveUpdateAPIView):
 serializer_class=EmployeeSeparationSerializer
 permission_classes=[CompanyStaffAccess]
 http_method_names=["get","patch","head","options"]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Somente RH, administradores e proprietários podem gerenciar desligamentos.")
  return EmployeeSeparation.objects.filter(company=membership.company).select_related("employee","responsible")
 def get_serializer_context(self):
  context=super().get_serializer_context(); context["company_id"]=self.kwargs["company_id"]; return context
 def perform_update(self,serializer):
  item=self.get_object()
  if item.status in ["completed","cancelled"]: raise ValidationError({"status":"O processo encerrado não pode ser editado."})
  if EmployeeSeparationSignature.objects.filter(separation=item).exists(): raise ValidationError({"signature":"O processo possui relatório assinado e não pode mais ser alterado."})
  before=item.checklist
  before_homologation=item.homologation_checklist
  item=serializer.save()
  if before!=item.checklist:
   write_audit_event(self.request,item.company,"separation.checklist_updated","employee_separation","Lista de conferência atualizada.",item.employee,{"checklist":item.checklist},item.id)
  if before_homologation!=item.homologation_checklist:
   write_audit_event(self.request,item.company,"separation.homologation_checklist_updated","employee_separation","Conferências de homologação atualizadas.",item.employee,{"homologation_checklist":item.homologation_checklist},item.id)

@api_view(["POST"])
@permission_classes([CompanyStaffAccess])
def approve_employee_separation(request,company_id,separation_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Somente RH, administradores e proprietários podem homologar desligamentos.")
 with transaction.atomic():
  item=get_object_or_404(EmployeeSeparation.objects.select_for_update(),company=membership.company,pk=separation_id)
  if item.status in ["completed","cancelled"]: raise ValidationError({"status":"O processo está encerrado."})
  if item.approved_at: return Response({"approved":True,"message":"Este processo já foi homologado."})
  if item.status!="in_review": raise ValidationError({"status":"Envie o processo para conferência antes da homologação."})
  if not item.termination_date: raise ValidationError({"termination_date":"Informe a data efetiva do desligamento."})
  pending=[entry.get("label","Item") for entry in item.checklist if not entry.get("done")]
  pending += [entry.get("label","Item") for entry in item.homologation_checklist if not entry.get("done")]
  if pending: raise ValidationError({"checklist":"Existem conferências pendentes: "+", ".join(pending)})
  if not EmployeeDocument.objects.filter(company=membership.company,separation=item).exists():
   raise ValidationError({"documents":"Anexe ao menos um documento rescisório antes da homologação."})
  item.approved_by=request.user; item.approved_at=timezone.now(); item.approval_notes=str(request.data.get("notes",""))[:500]
  item.save(update_fields=["approved_by","approved_at","approval_notes","updated_at"])
  write_audit_event(request,membership.company,"separation.homologated","employee_separation","Homologação final aprovada pelo RH.",item.employee,{"approval_notes":item.approval_notes},item.id)
 return Response({"approved":True,"approved_at":item.approved_at,"message":"Homologação aprovada. O processo está liberado para conclusão."})

@api_view(["POST"])
@permission_classes([CompanyStaffAccess])
def complete_employee_separation(request,company_id,separation_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Somente RH, administradores e proprietários podem concluir desligamentos.")
 with transaction.atomic():
  item=get_object_or_404(EmployeeSeparation.objects.select_for_update().select_related("employee"),company=membership.company,pk=separation_id)
  if item.status=="completed": return Response({"completed":True,"message":"Este desligamento já foi concluído."})
  if item.status=="cancelled": raise ValidationError({"status":"Não é possível concluir um processo cancelado."})
  if not item.approved_at: raise ValidationError({"approval":"A homologação final do RH é obrigatória antes da conclusão."})
  if not item.termination_date: raise ValidationError({"termination_date":"Informe a data efetiva do desligamento antes de concluir."})
  pending=[entry.get("label","Item") for entry in item.checklist if not entry.get("done")]
  if pending: raise ValidationError({"checklist":"Conclua os itens pendentes: "+", ".join(pending)})
  employee=Employee.objects.select_for_update().get(pk=item.employee_id,company=membership.company)
  employee.is_active=False; employee.save(update_fields=["is_active","updated_at"])
  item.status="completed"; item.completed_at=timezone.now(); item.save(update_fields=["status","completed_at","updated_at"])
  write_audit_event(request,membership.company,"separation.completed","employee_separation",f"Desligamento concluído para {employee.full_name}. Cadastro e histórico preservados.",employee,{"termination_date":str(item.termination_date),"reason":item.reason},item.id)
 return Response({"completed":True,"employee_id":employee.id,"message":"Desligamento concluído. O colaborador foi inativado e seu histórico foi preservado."})

@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def employee_separation_history(request,company_id,separation_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Somente RH, administradores e proprietários podem consultar o histórico.")
 item=get_object_or_404(EmployeeSeparation,company=membership.company,pk=separation_id)
 events=AuditEvent.objects.filter(company=membership.company,entity_type="employee_separation",entity_id=str(item.id)).select_related("actor").order_by("-created_at","-id")
 return Response([{"id":event.id,"action":event.action,"description":event.description,"actor_name":event.actor.get_full_name() or event.actor.get_username(),"created_at":event.created_at,"metadata":event.metadata} for event in events[:100]])



def separation_signature_hash(item,documents):
 payload={
  "company_id":item.company_id,"company_name":item.company.name,"separation_id":item.id,"employee_id":item.employee_id,
  "employee":{"name":item.employee.full_name,"number":item.employee.employee_number,"job_title":item.employee.job_title,"department_id":item.employee.department_id,"department_name":item.employee.department.name if item.employee.department_id else "","unit_id":item.employee.unit_id,"unit_name":item.employee.unit.name if item.employee.unit_id else ""},
  "reason":item.reason,"request_date":str(item.request_date),
  "planned_last_working_day":str(item.planned_last_working_day or ""),
  "termination_date":str(item.termination_date or ""),"notes":item.notes,
  "checklist":item.checklist,"homologation_checklist":item.homologation_checklist,
  "approved_by_id":item.approved_by_id,"approved_at":item.approved_at.isoformat() if item.approved_at else "",
  "approval_notes":item.approval_notes,
  "documents":[{"id":doc.id,"title":doc.title,"filename":doc.original_filename,"issued_at":str(doc.issued_at or ""),"expires_at":str(doc.expires_at or ""),"created_at":doc.created_at.isoformat(),"uploaded_by_id":doc.uploaded_by_id} for doc in documents]
 }
 canonical=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str)
 return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@api_view(["POST"])
@permission_classes([CompanyStaffAccess])
def sign_employee_separation(request,company_id,separation_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem assinar o relatório.")
 with transaction.atomic():
  item=get_object_or_404(EmployeeSeparation.objects.select_for_update(of=("self",)).select_related("employee","approved_by"),company=membership.company,pk=separation_id)
  if not item.approved_at:
   raise ValidationError({"approval":"A homologação precisa estar aprovada antes da assinatura."})
  documents=list(EmployeeDocument.objects.filter(company=membership.company,separation=item).order_by("id"))
  digest=separation_signature_hash(item,documents)
  signature=EmployeeSeparationSignature.objects.filter(separation=item).first()
  if signature:
   return Response({"signed":True,"already_signed":True,"signature":{"signer_name":signature.signer_name,"signer_role":signature.signer_role,"signed_at":signature.signed_at,"report_hash":signature.report_hash,"integrity_valid":signature.report_hash==digest}})
  signer_name=request.user.get_full_name() or request.user.get_username()
  signature=EmployeeSeparationSignature.objects.create(separation=item,signer=request.user,signer_name=signer_name,signer_role=membership.role,report_hash=digest)
  write_audit_event(request,membership.company,"separation.report_signed","employee_separation",f"Relatório de desligamento assinado eletronicamente por {signer_name}.",item.employee,{"signer_role":membership.role,"report_hash":digest},item.id)
 return Response({"signed":True,"signature":{"signer_name":signature.signer_name,"signer_role":signature.signer_role,"signed_at":signature.signed_at,"report_hash":signature.report_hash,"integrity_valid":True}},status=201)



@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def employee_separation_final_report(request,company_id,separation_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem emitir o relatório.")
 item=get_object_or_404(EmployeeSeparation.objects.select_related("employee","employee__department","employee__unit","responsible","approved_by"),company=membership.company,pk=separation_id)
 if not item.approved_at:
  raise ValidationError({"approval":"O relatório final só pode ser emitido após a homologação do RH."})
 documents=EmployeeDocument.objects.filter(company=membership.company,separation=item).order_by("created_at","id")
 signature=EmployeeSeparationSignature.objects.select_related("signer").filter(separation=item).first()
 signature_hash=separation_signature_hash(item,list(documents)) if signature else ""
 events=AuditEvent.objects.filter(company=membership.company,entity_type="employee_separation",entity_id=str(item.id)).select_related("actor").order_by("created_at","id")
 employee=item.employee
 return Response({
  "company_name":membership.company.name,
  "separation":{"id":item.id,"reason":item.get_reason_display(),"request_date":item.request_date,"planned_last_working_day":item.planned_last_working_day,"termination_date":item.termination_date,"status":item.get_status_display(),"notes":item.notes,"created_at":item.created_at,"completed_at":item.completed_at,"responsible":item.responsible.get_full_name() or item.responsible.get_username(),"approved_by":item.approved_by.get_full_name() or item.approved_by.get_username() if item.approved_by else "","approved_at":item.approved_at,"approval_notes":item.approval_notes},
  "employee":{"name":employee.full_name,"number":employee.employee_number,"job_title":employee.job_title,"department":employee.department.name if employee.department_id else "","unit":employee.unit.name if employee.unit_id else ""},
  "checklist":item.checklist,
  "homologation_checklist":item.homologation_checklist,
  "documents":[{"title":doc.title,"filename":doc.original_filename,"issued_at":doc.issued_at,"expires_at":doc.expires_at,"created_at":doc.created_at,"uploaded_by":doc.uploaded_by.get_full_name() or doc.uploaded_by.get_username()} for doc in documents],
  "signature":{"signer_name":signature.signer_name,"signer_role":signature.signer_role,"signed_at":signature.signed_at,"report_hash":signature.report_hash,"integrity_valid":signature.report_hash==signature_hash} if signature else None,
  "history":[{"description":event.description,"actor":event.actor.get_full_name() or event.actor.get_username(),"created_at":event.created_at} for event in events]
 })


class EmployeeSeparationDocumentListCreateView(generics.ListCreateAPIView):
 serializer_class=EmployeeDocumentSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_separation(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Somente RH, administradores e proprietários podem gerenciar documentos de desligamento.")
  return get_object_or_404(EmployeeSeparation.objects.select_related("employee"),company=membership.company,pk=self.kwargs["separation_id"])
 def get_queryset(self):
  separation=self.get_separation()
  return EmployeeDocument.objects.filter(company=separation.company,separation=separation).select_related("employee","admission","separation","uploaded_by")
 def get_serializer_context(self):
  context=super().get_serializer_context(); context["company_id"]=self.kwargs["company_id"]; context["separation"]=self.get_separation(); return context
 def perform_create(self,serializer):
  separation=self.get_separation()
  if EmployeeSeparationSignature.objects.filter(separation=separation).exists(): raise ValidationError({"signature":"Não é possível anexar documentos após a assinatura eletrônica."})
  if separation.status in [EmployeeSeparation.Status.COMPLETED,EmployeeSeparation.Status.CANCELLED]:
   raise ValidationError({"separation":"Não é possível anexar documentos a um processo encerrado."})
  document=serializer.save(company=separation.company,employee=separation.employee,separation=separation,uploaded_by=self.request.user,category=EmployeeDocument.Category.TERMINATION)
  write_audit_event(self.request,separation.company,"separation.document_uploaded","employee_separation",f"Documento rescisório anexado para {separation.employee.full_name}: {document.title}.",separation.employee,{"document_id":document.id,"file_size":document.file_size},separation.id)


class EmployeeTrainingListCreateView(generics.ListCreateAPIView):
 serializer_class=EmployeeTrainingSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Somente RH, administradores e proprietários podem acessar treinamentos.")
  queryset=EmployeeTraining.objects.filter(company=membership.company).select_related("employee","created_by").prefetch_related("certificate_documents")
  employee_id=self.request.query_params.get("employee")
  status=self.request.query_params.get("status")
  if employee_id: queryset=queryset.filter(employee_id=employee_id)
  if status: queryset=queryset.filter(status=status)
  return queryset
 def get_serializer_context(self):
  context=super().get_serializer_context();context["company_id"]=self.kwargs["company_id"];return context
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]: raise PermissionDenied("Seu perfil não pode cadastrar treinamentos.")
  employee=serializer.validated_data["employee"]
  training=serializer.save(company=membership.company,created_by=self.request.user)
  write_audit_event(self.request,membership.company,"training.created","employee_training",f"Treinamento {training.course_name} cadastrado para {employee.full_name}.",employee,{"training_id":training.id,"status":training.status},training.id)


class EmployeeTrainingDetailView(generics.RetrieveUpdateDestroyAPIView):
 serializer_class=EmployeeTrainingSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Somente RH, administradores e proprietários podem gerenciar treinamentos.")
  return EmployeeTraining.objects.filter(company=membership.company).select_related("employee","created_by")
 def get_serializer_context(self):
  context=super().get_serializer_context();context["company_id"]=self.kwargs["company_id"];return context
 def perform_update(self,serializer):
  item=serializer.save()
  write_audit_event(self.request,item.company,"training.updated","employee_training",f"Treinamento {item.course_name} atualizado para {item.employee.full_name}.",item.employee,{"training_id":item.id,"status":item.status},item.id)
 def perform_destroy(self,instance):
  if instance.status==EmployeeTraining.Status.COMPLETED:
   raise ValidationError({"training":"Treinamentos concluídos não podem ser excluídos; altere o registro apenas mediante correção autorizada."})
  write_audit_event(self.request,instance.company,"training.deleted","employee_training",f"Treinamento {instance.course_name} removido de {instance.employee.full_name}.",instance.employee,{"training_id":instance.id},instance.id)
  instance.delete()


class EmployeeTrainingDocumentListCreateView(generics.ListCreateAPIView):
 serializer_class=EmployeeDocumentSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_training(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Somente RH, administradores e proprietários podem gerenciar certificados.")
  return get_object_or_404(EmployeeTraining.objects.select_related("employee"),company=membership.company,pk=self.kwargs["training_id"])
 def get_queryset(self):
  training=self.get_training()
  return EmployeeDocument.objects.filter(company=training.company,training=training).select_related("employee","training","uploaded_by")
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
  context["training"]=self.get_training()
  return context
 def perform_create(self,serializer):
  training=self.get_training()
  document=serializer.save(company=training.company,employee=training.employee,training=training,category=EmployeeDocument.Category.EDUCATION,uploaded_by=self.request.user)
  write_audit_event(self.request,training.company,"training.certificate_uploaded","employee_training",f"Certificado anexado ao treinamento {training.course_name} de {training.employee.full_name}.",training.employee,{"training_id":training.id,"document_id":document.id,"file_size":document.file_size},training.id)


def add_months_to_date(value,months):
 month_index=value.month-1+months
 year=value.year+month_index//12
 month=month_index%12+1
 day=min(value.day,calendar.monthrange(year,month)[1])
 return date(year,month,day)


class EmployeeTrainingRequirementListCreateView(generics.ListCreateAPIView):
 serializer_class=EmployeeTrainingRequirementSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Somente RH, administradores e proprietários podem acessar a matriz de treinamentos.")
  return EmployeeTrainingRequirement.objects.filter(company=membership.company).select_related("department","created_by")
 def get_serializer_context(self):
  context=super().get_serializer_context();context["company_id"]=self.kwargs["company_id"];return context
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode cadastrar exigências de treinamento.")
  item=serializer.save(company=membership.company,created_by=self.request.user)
  write_audit_event(self.request,membership.company,"training_requirement.created","employee_training_requirement",f"Exigência de treinamento {item.course_name} cadastrada.",None,{"requirement_id":item.id,"department_id":item.department_id,"job_title":item.job_title},item.id)


class EmployeeTrainingRequirementDetailView(generics.RetrieveUpdateDestroyAPIView):
 serializer_class=EmployeeTrainingRequirementSerializer
 permission_classes=[CompanyStaffAccess]
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Somente RH, administradores e proprietários podem gerenciar exigências.")
  return EmployeeTrainingRequirement.objects.filter(company=membership.company).select_related("department")
 def get_serializer_context(self):
  context=super().get_serializer_context();context["company_id"]=self.kwargs["company_id"];return context
 def perform_update(self,serializer):
  item=serializer.save()
  write_audit_event(self.request,item.company,"training_requirement.updated","employee_training_requirement",f"Exigência de treinamento {item.course_name} atualizada.",None,{"requirement_id":item.id},item.id)
 def perform_destroy(self,instance):
  write_audit_event(self.request,instance.company,"training_requirement.deleted","employee_training_requirement",f"Exigência de treinamento {instance.course_name} removida.",None,{"requirement_id":instance.id},instance.id)
  instance.delete()


@api_view(["GET"])
@permission_classes([CompanyStaffAccess])
def employee_training_compliance_matrix(request,company_id):
 membership=get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=company_id,user=request.user,is_active=True,company__status=Company.Status.ACTIVE)
 if membership.role not in ["owner","admin","hr"]:
  raise PermissionDenied("Somente RH, administradores e proprietários podem consultar a matriz.")
 today=timezone.localdate()
 employees=list(Employee.objects.filter(company=membership.company,is_active=True).select_related("department").order_by("full_name"))
 requirements=list(EmployeeTrainingRequirement.objects.filter(company=membership.company,is_active=True).select_related("department"))
 completed=list(EmployeeTraining.objects.filter(company=membership.company,status=EmployeeTraining.Status.COMPLETED).select_related("employee").order_by("-end_date","-start_date"))
 rows=[]
 counts={"compliant":0,"expiring":0,"expired":0,"pending":0}
 for employee in employees:
  for requirement in requirements:
   if requirement.department_id and requirement.department_id!=employee.department_id: continue
   if requirement.job_title and requirement.job_title.strip().casefold()!=employee.job_title.strip().casefold(): continue
   matches=[training for training in completed if training.employee_id==employee.id and training.course_name.strip().casefold()==requirement.course_name.strip().casefold()]
   latest=matches[0] if matches else None
   completed_on=(latest.end_date or latest.start_date) if latest else None
   due_date=add_months_to_date(completed_on,requirement.validity_months) if completed_on and requirement.validity_months else None
   if not latest: status="pending"
   elif due_date and due_date<today: status="expired"
   elif due_date and (due_date-today).days<=requirement.due_soon_days: status="expiring"
   else: status="compliant"
   counts[status]+=1
   rows.append({"employee_id":employee.id,"employee_name":employee.full_name,"employee_number":employee.employee_number,"department":employee.department.name if employee.department_id else "Sem departamento","job_title":employee.job_title,"requirement_id":requirement.id,"course_name":requirement.course_name,"completed_on":completed_on,"due_date":due_date,"status":status,"status_label":{"compliant":"Em dia","expiring":"Próximo do vencimento","expired":"Vencido","pending":"Pendente"}[status],"training_id":latest.id if latest else None})
 return Response({"as_of":today,"summary":{"employees":len(employees),"requirements":len(requirements),"items":len(rows),**counts},"results":rows})
