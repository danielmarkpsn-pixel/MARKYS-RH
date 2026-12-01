from rest_framework.permissions import IsAuthenticated

from .models import CompanyMembership


class CompanyStaffAccess(IsAuthenticated):
 """Exige autenticação e nega o acesso aos dados da empresa ao perfil básico de colaborador.

 O perfil "employee" não pode consultar listas e relatórios da empresa (inclui afastamentos
 médicos, ponto e dados pessoais dos colegas). Usuários sem vínculo ativo com a empresa
 continuam sendo tratados pela própria view (resposta 404), para não revelar a existência
 da empresa nem alterar o comportamento já validado pelos testes de isolamento.
 """
 message="Seu perfil não tem acesso aos dados desta empresa."

 def has_permission(self,request,view):
  if not super().has_permission(request,view):
   return False
  company_id=getattr(view,"kwargs",{}).get("company_id")
  if company_id is None:
   return True
  role=CompanyMembership.objects.filter(company_id=company_id,user=request.user,is_active=True).values_list("role",flat=True).first()
  return role!=CompanyMembership.Role.EMPLOYEE
