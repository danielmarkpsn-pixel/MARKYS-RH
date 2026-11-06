from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from .models import Company, Membership

class TenantIsolationTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='rh-user', password='a-strong-test-password-123')
        self.company_a = Company.objects.create(name='Empresa A')
        self.company_b = Company.objects.create(name='Empresa B')
        Membership.objects.create(user=self.user, company=self.company_a, role=Membership.Role.HR)
        self.client.force_authenticate(user=self.user)

    def test_user_can_access_own_company_context(self):
        response = self.client.get('/api/company/context/', HTTP_X_COMPANY_ID=str(self.company_a.id))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['company']['name'], 'Empresa A')

    def test_user_cannot_access_another_company_context(self):
        response = self.client.get('/api/company/context/', HTTP_X_COMPANY_ID=str(self.company_b.id))
        self.assertEqual(response.status_code, 403)

    def test_company_context_requires_company_header(self):
        response = self.client.get('/api/company/context/')
        self.assertEqual(response.status_code, 403)
