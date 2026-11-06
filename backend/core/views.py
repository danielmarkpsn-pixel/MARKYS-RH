from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .permissions import HasActiveCompanyMembership

@api_view(['GET'])
@permission_classes([AllowAny])
def health(request):
    return Response({'status': 'ok', 'service': 'markys-rh-api'})

@api_view(['GET'])
@permission_classes([IsAuthenticated, HasActiveCompanyMembership])
def company_context(request):
    company = request.company
    return Response({
        'company': {'id': str(company.id), 'name': company.name, 'plan': company.plan_code,
                    'active_employee_limit': company.active_employee_limit},
        'membership': {'role': request.company_membership.role},
    })
