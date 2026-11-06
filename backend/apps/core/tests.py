from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from .models import Company,CompanyMembership,Employee

User=get_user_model()

class EmployeeTenantAndLimitTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa A",document="12345678000195",active_employee_limit=2)
  self.user=User.objects.create_user(username="rh-a",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/employees/"
 def payload(self,n):
  return {"employee_number":str(n),"full_name":f"Colaborador {n}","birth_date":"1990-01-01","hire_date":"2026-01-01","weekly_hours":"40.00"}
 def test_company_limit_blocks_new_active_employee(self):
  self.assertEqual(self.client.post(self.url,self.payload(1),format="json").status_code,201)
  self.assertEqual(self.client.post(self.url,self.payload(2),format="json").status_code,201)
  response=self.client.post(self.url,self.payload(3),format="json")
  self.assertEqual(response.status_code,400)
  self.assertIn("limit",response.data)
 def test_company_cannot_read_another_company_employees(self):
  other=Company.objects.create(name="Empresa B",document="98765432000198")
  Employee.objects.create(company=other,employee_number="B-001",full_name="Pessoa Empresa B",birth_date=date(1990,1,1))
  response=self.client.get(self.url)
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.data),0)
 def test_employee_belongs_to_authenticated_company(self):
  response=self.client.post(self.url,self.payload(10),format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["company"],self.company.id)

class CompanyRegistrationTests(TestCase):
 def test_registration_creates_starter_company_and_owner(self):
  response=self.client.post("/api/auth/register-company/",{
   "company_name":"Nova Empresa","document":"12.345.678/0001-95",
   "owner_name":"Pessoa Responsável","email":"responsavel@example.com",
   "password":"UmaSenhaMuitoForte!2026","password_confirm":"UmaSenhaMuitoForte!2026",
  },content_type="application/json")
  self.assertEqual(response.status_code,201)
  company=Company.objects.get(document="12345678000195")
  membership=CompanyMembership.objects.get(company=company)
  self.assertEqual(company.plan_code,"starter")
  self.assertEqual(company.active_employee_limit,100)
  self.assertEqual(membership.role,CompanyMembership.Role.OWNER)
