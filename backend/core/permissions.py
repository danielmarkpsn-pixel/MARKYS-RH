from rest_framework.permissions import BasePermission
from .models import Membership

class HasActiveCompanyMembership(BasePermission):
    """Exige vínculo ativo com a empresa selecionada no contexto da requisição."""
    message = 'Você não possui acesso ativo a esta empresa.'

    def has_permission(self, request, view):
        company_id = request.headers.get('X-Company-ID')
        if not company_id or not request.user or not request.user.is_authenticated:
            return False
        membership = Membership.objects.filter(
            user=request.user, company_id=company_id, is_active=True,
            company__status='active'
        ).select_related('company').first()
        if membership is None:
            return False
        request.company_membership = membership
        request.company = membership.company
        return True
