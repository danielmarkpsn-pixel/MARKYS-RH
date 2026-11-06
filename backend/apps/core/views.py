from django.db import connection,transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.decorators import api_view,permission_classes
from rest_framework.exceptions import PermissionDenied,ValidationError
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework.response import Response
from .models import Company,CompanyMembership,CompanyUnit,Department,Employee,LeaveRecord,TimeEntry
from .serializers import MembershipSerializer,CompanyUnitSerializer,DepartmentSerializer,EmployeeSerializer,CompanyRegistrationSerializer,LeaveRecordSerializer,TimeEntrySerializer

@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
 try:
  connection.ensure_connection()
  return Response({"status":"ok","database":"ok"})
 except Exception:
  return Response({"status":"degraded","database":"unavailable"},status=503)

class CompanyRegistrationView(generics.CreateAPIView):
 serializer_class=CompanyRegistrationSerializer
 permission_classes=[AllowAny]
 authentication_classes=[]

class MyCompaniesView(generics.ListAPIView):
 serializer_class=MembershipSerializer
 permission_classes=[IsAuthenticated]
 def get_queryset(self):
  return CompanyMembership.objects.filter(user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE).select_related("company")

class TenantListCreateView(generics.ListCreateAPIView):
 permission_classes=[IsAuthenticated]
 model=None
 serializer_class=None
 def get_membership(self):
  return get_object_or_404(CompanyMembership.objects.select_related("company"),company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status=Company.Status.ACTIVE)
 def get_queryset(self):
  return self.model.objects.filter(company_id=self.kwargs["company_id"],company__memberships__user=self.request.user,company__memberships__is_active=True,company__status=Company.Status.ACTIVE).distinct()
 def perform_create(self,serializer):
  membership=self.get_membership()
  if membership.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode realizar este cadastro.")
  serializer.save(company=membership.company)

class CompanyUnitListCreateView(TenantListCreateView):
 model=CompanyUnit
 serializer_class=CompanyUnitSerializer

class DepartmentListCreateView(TenantListCreateView):
 model=Department
 serializer_class=DepartmentSerializer

class EmployeeListCreateView(TenantListCreateView):
 model=Employee
 serializer_class=EmployeeSerializer
 def get_queryset(self):
  return super().get_queryset().select_related("unit","department")
 def get_serializer_context(self):
  context=super().get_serializer_context()
  context["company_id"]=self.kwargs["company_id"]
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
  serializer.save(company=company)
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
  serializer.save()


class EmployeeDetailView(generics.RetrieveUpdateAPIView):
 serializer_class=EmployeeSerializer
 permission_classes=[IsAuthenticated]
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
   serializer.save()


class LeaveRecordListCreateView(TenantListCreateView):
 model=LeaveRecord
 serializer_class=LeaveRecordSerializer
 def get_queryset(self):
  return super().get_queryset().select_related("employee").order_by("-start_date","employee__full_name")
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
  serializer.save(company=company)

class LeaveRecordDetailView(generics.RetrieveUpdateAPIView):
 serializer_class=LeaveRecordSerializer
 permission_classes=[IsAuthenticated]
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
  serializer.save()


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
  serializer.save(company=company)
