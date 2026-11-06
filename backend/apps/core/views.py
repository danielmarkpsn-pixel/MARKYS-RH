from django.db import connection
from rest_framework.decorators import api_view,permission_classes
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework.response import Response
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from .models import CompanyMembership,CompanyUnit,Department
from .serializers import MembershipSerializer,CompanyUnitSerializer,DepartmentSerializer
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
 try:
  connection.ensure_connection()
  return Response({"status":"ok","database":"ok"})
 except Exception:
  return Response({"status":"degraded","database":"unavailable"},status=503)
class MyCompaniesView(generics.ListAPIView):
 serializer_class=MembershipSerializer
 permission_classes=[IsAuthenticated]
 def get_queryset(self):
  return CompanyMembership.objects.filter(user=self.request.user,is_active=True,company__status="active").select_related("company")
class TenantListCreateView(generics.ListCreateAPIView):
 permission_classes=[IsAuthenticated]
 model=None
 serializer_class=None
 def get_queryset(self):
  return self.model.objects.filter(company_id=self.kwargs["company_id"],company__memberships__user=self.request.user,company__memberships__is_active=True,company__status="active").distinct()
 def perform_create(self,serializer):
  try:
   m=CompanyMembership.objects.get(company_id=self.kwargs["company_id"],user=self.request.user,is_active=True,company__status="active")
  except CompanyMembership.DoesNotExist:
   raise PermissionDenied("Você não possui acesso a esta empresa.")
  if m.role not in ["owner","admin","hr"]:
   raise PermissionDenied("Seu perfil não pode realizar este cadastro.")
  serializer.save(company=m.company)
class CompanyUnitListCreateView(TenantListCreateView):
 model=CompanyUnit
 serializer_class=CompanyUnitSerializer
class DepartmentListCreateView(TenantListCreateView):
 model=Department
 serializer_class=DepartmentSerializer
