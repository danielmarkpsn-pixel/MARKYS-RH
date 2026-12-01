from datetime import date,datetime,timedelta
from io import BytesIO
from PIL import Image
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase,TestCase,override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient
from .models import Company,CompanyMembership,Department,Employee,LeaveRecord,WorkSchedule,EmployeeScheduleAssignment,VacationPeriod,AttendanceReview,AuditEvent,HRNotification,TimeEntry,EmployeeDocument,EmployeeAdmission,EmployeeSeparation,EmployeeSeparationSignature,EmployeeTraining,EmployeeTrainingRequirement,TimeBankAdjustment,CompanyUnit
from . import validators,indicators,importers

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
 def setUp(self):
  self.client=APIClient()
 def payload(self):
  return {
   "company_name":"Nova Empresa","document":"12.345.678/0001-95",
   "owner_name":"Pessoa Responsável","email":"responsavel@example.com",
   "password":"UmaSenhaMuitoForte!2026","password_confirm":"UmaSenhaMuitoForte!2026",
  }
 def test_public_company_registration_is_blocked(self):
  response=self.client.post("/api/auth/register-company/",self.payload(),content_type="application/json")
  self.assertEqual(response.status_code,401)
  self.assertFalse(Company.objects.filter(document="12345678000195").exists())
 def test_non_staff_company_owner_cannot_provision_another_company(self):
  user=User.objects.create_user(username="owner@example.com",email="owner@example.com",password="SenhaForte!2026")
  company=Company.objects.create(name="Empresa existente",document="12345678000195")
  CompanyMembership.objects.create(company=company,user=user,role=CompanyMembership.Role.OWNER)
  self.client.force_authenticate(user)
  response=self.client.post("/api/auth/register-company/",self.payload(),format="json")
  self.assertEqual(response.status_code,403)
 def test_platform_staff_can_create_starter_company_and_owner(self):
  admin=User.objects.create_superuser(username="platform-admin",email="platform@example.com",password="SenhaForte!2026")
  self.client.force_authenticate(admin)
  response=self.client.post("/api/auth/register-company/",self.payload(),format="json")
  self.assertEqual(response.status_code,201)
  company=Company.objects.get(document="12345678000195")
  membership=CompanyMembership.objects.get(company=company)
  self.assertEqual(company.plan_code,"starter")
  self.assertEqual(company.active_employee_limit,100)
  self.assertEqual(membership.role,CompanyMembership.Role.OWNER)
  owner=User.objects.get(pk=membership.user_id)
  self.assertTrue(owner.check_password("UmaSenhaMuitoForte!2026"))
  self.assertTrue(owner.password.startswith("argon2$"))


class LeaveRecordTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Férias",document="11222333000181")
  self.user=User.objects.create_user(username="rh-ferias",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="F-001",full_name="Colaborador Férias")
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/leaves/"
 def payload(self,**overrides):
  data={"employee":self.employee.id,"kind":"vacation","start_date":"2026-12-01","end_date":"2026-12-15","status":"requested","notes":"Planejamento anual"}
  data.update(overrides)
  return data
 def test_hr_can_create_leave_record(self):
  response=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["duration_days"],15)
  self.assertEqual(LeaveRecord.objects.get().company_id,self.company.id)
 def test_employee_leave_history_returns_only_selected_employee_records(self):
  LeaveRecord.objects.create(company=self.company,employee=self.employee,kind="vacation",start_date="2026-12-01",end_date="2026-12-15",status="completed")
  other=Employee.objects.create(company=self.company,employee_number="F-002",full_name="Outro Colaborador")
  LeaveRecord.objects.create(company=self.company,employee=other,kind="medical_leave",start_date="2026-12-20",end_date="2026-12-21",status="completed")
  response=self.client.get(f"/api/companies/{self.company.id}/employees/{self.employee.id}/leave-history/")
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.data),1)
  self.assertEqual(response.data[0]["employee"],self.employee.id)

 def test_employee_leave_history_does_not_expose_other_company_records(self):
  other_company=Company.objects.create(name="Outra Empresa",document="99888777000166")
  other_employee=Employee.objects.create(company=other_company,employee_number="F-003",full_name="Pessoa Externa")
  response=self.client.get(f"/api/companies/{self.company.id}/employees/{other_employee.id}/leave-history/")
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.data,[])
 def test_end_date_cannot_be_before_start_date(self):
  response=self.client.post(self.url,self.payload(end_date="2026-11-30"),format="json")
  self.assertEqual(response.status_code,400)
 def test_overlapping_period_for_same_employee_is_rejected(self):
  LeaveRecord.objects.create(company=self.company,employee=self.employee,kind="vacation",start_date="2026-12-01",end_date="2026-12-15",status="approved")
  response=self.client.post(self.url,self.payload(start_date="2026-12-15",end_date="2026-12-20"),format="json")
  self.assertEqual(response.status_code,400)
  self.assertIn("conflita",str(response.data["start_date"]))
 def test_non_overlapping_period_for_same_employee_is_allowed(self):
  LeaveRecord.objects.create(company=self.company,employee=self.employee,kind="vacation",start_date="2026-12-01",end_date="2026-12-15",status="approved")
  response=self.client.post(self.url,self.payload(start_date="2026-12-16",end_date="2026-12-20"),format="json")
  self.assertEqual(response.status_code,201)
 def test_cancelled_record_does_not_block_period(self):
  LeaveRecord.objects.create(company=self.company,employee=self.employee,kind="vacation",start_date="2026-12-01",end_date="2026-12-15",status="cancelled")
  response=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(response.status_code,201)
 def test_updating_record_does_not_conflict_with_itself(self):
  record=LeaveRecord.objects.create(company=self.company,employee=self.employee,kind="vacation",start_date="2026-12-01",end_date="2026-12-15",status="requested")
  response=self.client.patch(f"/api/companies/{self.company.id}/leaves/{record.id}/",{"end_date":"2026-12-18"},format="json")
  self.assertEqual(response.status_code,200)
 def test_employee_from_another_company_is_rejected(self):
  other=Company.objects.create(name="Outra Empresa",document="11222333000182")
  foreign=Employee.objects.create(company=other,employee_number="X-001",full_name="Pessoa Externa")
  response=self.client.post(self.url,self.payload(employee=foreign.id),format="json")
  self.assertEqual(response.status_code,400)
 def test_company_cannot_list_another_company_leave_records(self):
  other=Company.objects.create(name="Outra Empresa",document="11222333000182")
  foreign=Employee.objects.create(company=other,employee_number="X-001",full_name="Pessoa Externa")
  LeaveRecord.objects.create(company=other,employee=foreign,start_date="2026-12-01",end_date="2026-12-02")
  response=self.client.get(self.url)
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.data),0)



class VacationPeriodTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Saldo",document="33444555000190")
  self.user=User.objects.create_user(username="rh-saldo",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="V-001",full_name="Colaborador Férias")
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/vacation-periods/"
  self.leave_url=f"/api/companies/{self.company.id}/leaves/"
 def payload(self,**overrides):
  data={"employee":self.employee.id,"acquisition_start":"2025-01-01","acquisition_end":"2025-12-31","entitlement_days":30,"notes":"Período cadastrado pelo RH"}
  data.update(overrides)
  return data
 def test_hr_can_create_vacation_period_with_configurable_entitlement(self):
  response=self.client.post(self.url,self.payload(entitlement_days=25),format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["entitlement_days"],25)
  self.assertEqual(response.data["days_available"],25)
 def test_period_rejects_end_before_start(self):
  response=self.client.post(self.url,self.payload(acquisition_end="2024-12-31"),format="json")
  self.assertEqual(response.status_code,400)
 def test_duplicate_acquisition_start_is_rejected(self):
  self.client.post(self.url,self.payload(),format="json")
  response=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(response.status_code,400)
 def test_overlapping_acquisition_range_is_rejected(self):
  self.client.post(self.url,self.payload(),format="json")
  response=self.client.post(self.url,self.payload(acquisition_start="2025-06-01",acquisition_end="2026-05-31"),format="json")
  self.assertEqual(response.status_code,400)
  self.assertIn("sobrepõe",str(response.data["acquisition_start"]))

 def test_adjacent_acquisition_ranges_are_allowed(self):
  self.client.post(self.url,self.payload(),format="json")
  response=self.client.post(self.url,self.payload(acquisition_start="2026-01-01",acquisition_end="2026-12-31"),format="json")
  self.assertEqual(response.status_code,201)

 def test_updating_period_does_not_conflict_with_itself(self):
  period=self.client.post(self.url,self.payload(),format="json").data
  response=self.client.patch(f"{self.url}{period['id']}/",{"notes":"Atualização administrativa"},format="json")
  self.assertEqual(response.status_code,200)

 def test_entitlement_cannot_be_reduced_below_allocated_days(self):
  period=self.client.post(self.url,self.payload(entitlement_days=10),format="json").data
  self.client.post(self.leave_url,{"employee":self.employee.id,"kind":"vacation","start_date":"2026-02-01","end_date":"2026-02-08","status":"approved","vacation_period":period["id"]},format="json")
  response=self.client.patch(f"{self.url}{period['id']}/",{"entitlement_days":5},format="json")
  self.assertEqual(response.status_code,400)

 def test_vacation_requests_reserve_days_and_completed_leave_consumes_them(self):
  period=self.client.post(self.url,self.payload(),format="json").data
  response=self.client.post(self.leave_url,{"employee":self.employee.id,"kind":"vacation","start_date":"2026-02-01","end_date":"2026-02-05","status":"approved","vacation_period":period["id"]},format="json")
  self.assertEqual(response.status_code,201)
  period_response=self.client.get(self.url)
  self.assertEqual(period_response.data[0]["days_reserved"],5)
  self.assertEqual(period_response.data[0]["days_available"],25)
  self.client.patch(f"{self.leave_url}{response.data['id']}/",{"status":"completed"},format="json")
  period_response=self.client.get(self.url)
  self.assertEqual(period_response.data[0]["days_used"],5)
  self.assertEqual(period_response.data[0]["days_reserved"],0)
  self.assertEqual(period_response.data[0]["days_available"],25)
 def test_period_cannot_be_linked_to_another_employee(self):
  period=self.client.post(self.url,self.payload(),format="json").data
  other=Employee.objects.create(company=self.company,employee_number="V-002",full_name="Outro")
  response=self.client.post(self.leave_url,{"employee":other.id,"kind":"vacation","start_date":"2026-02-01","end_date":"2026-02-05","vacation_period":period["id"]},format="json")
  self.assertEqual(response.status_code,400)
 def test_vacation_cannot_reserve_more_than_period_balance(self):
  period=self.client.post(self.url,self.payload(entitlement_days=10),format="json").data
  first=self.client.post(self.leave_url,{"employee":self.employee.id,"kind":"vacation","start_date":"2026-02-01","end_date":"2026-02-08","status":"approved","vacation_period":period["id"]},format="json")
  self.assertEqual(first.status_code,201)
  second=self.client.post(self.leave_url,{"employee":self.employee.id,"kind":"vacation","start_date":"2026-03-01","end_date":"2026-03-05","status":"requested","vacation_period":period["id"]},format="json")
  self.assertEqual(second.status_code,400)
  self.assertIn("saldo suficiente",str(second.data["vacation_period"]))
 def test_cancelled_vacation_releases_reserved_days(self):
  period=self.client.post(self.url,self.payload(entitlement_days=5),format="json").data
  first=self.client.post(self.leave_url,{"employee":self.employee.id,"kind":"vacation","start_date":"2026-02-01","end_date":"2026-02-05","status":"approved","vacation_period":period["id"]},format="json")
  self.assertEqual(first.status_code,201)
  self.client.patch(f"{self.leave_url}{first.data['id']}/",{"status":"cancelled"},format="json")
  second=self.client.post(self.leave_url,{"employee":self.employee.id,"kind":"vacation","start_date":"2026-03-01","end_date":"2026-03-05","status":"approved","vacation_period":period["id"]},format="json")
  self.assertEqual(second.status_code,201)

 def test_periods_are_scoped_to_company(self):
  other=Company.objects.create(name="Outra Empresa",document="33444555000191")
  foreign=Employee.objects.create(company=other,employee_number="OUT-01",full_name="Pessoa Externa")
  VacationPeriod.objects.create(company=other,employee=foreign,acquisition_start="2025-01-01",acquisition_end="2025-12-31")
  response=self.client.get(self.url)
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.data),0)


class TimeEntryTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Ponto",document="22333444000191")
  self.user=User.objects.create_user(username="rh-ponto",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="P-001",full_name="Colaborador Ponto")
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/time-entries/"
 def payload(self,**overrides):
  data={"employee":self.employee.id,"event_type":"clock_in","occurred_at":"2026-11-06T08:00:00-04:00","notes":"Registro manual"}
  data.update(overrides)
  return data
 def test_hr_can_create_time_entry(self):
  response=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["employee_name"],"Colaborador Ponto")

 def test_repeated_clock_in_is_rejected_until_previous_shift_is_closed(self):
  first=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(first.status_code,201)
  repeated=self.client.post(self.url,self.payload(occurred_at="2026-11-06T08:05:00-04:00"),format="json")
  self.assertEqual(repeated.status_code,400)
  self.assertIn("jornada aberta",str(repeated.data).lower())

 def test_break_end_requires_a_previous_break_start(self):
  self.client.post(self.url,self.payload(),format="json")
  response=self.client.post(self.url,self.payload(event_type="break_end",occurred_at="2026-11-06T12:00:00-04:00"),format="json")
  self.assertEqual(response.status_code,400)
  self.assertIn("intervalo",str(response.data).lower())

 def test_clock_out_requires_an_active_work_period(self):
  response=self.client.post(self.url,self.payload(event_type="clock_out"),format="json")
  self.assertEqual(response.status_code,400)
  self.assertIn("entrada",str(response.data).lower())

 def test_valid_clock_sequence_is_accepted(self):
  marks=[
   ("clock_in","2026-11-06T08:00:00-04:00"),
   ("break_start","2026-11-06T12:00:00-04:00"),
   ("break_end","2026-11-06T13:00:00-04:00"),
   ("clock_out","2026-11-06T17:00:00-04:00")
  ]
  for event,at in marks:
   response=self.client.post(self.url,self.payload(event_type=event,occurred_at=at),format="json")
   self.assertEqual(response.status_code,201,str(response.data))
 def test_cannot_register_employee_from_another_company(self):
  other=Company.objects.create(name="Empresa Externa",document="22333444000192")
  foreign=Employee.objects.create(company=other,employee_number="E-001",full_name="Pessoa Externa")
  response=self.client.post(self.url,self.payload(employee=foreign.id),format="json")
  self.assertEqual(response.status_code,400)
 def test_list_is_scoped_to_company(self):
  other=Company.objects.create(name="Empresa Externa",document="22333444000192")
  foreign=Employee.objects.create(company=other,employee_number="E-001",full_name="Pessoa Externa")
  from .models import TimeEntry
  TimeEntry.objects.create(company=other,employee=foreign,event_type="clock_in",occurred_at="2026-11-06T08:00:00Z")
  response=self.client.get(self.url)
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.data),0)


 def test_daily_summary_calculates_worked_time_delay_and_overtime(self):
  from .models import TimeEntry
  for event,at in [("clock_in","2026-11-06T08:20:00-04:00"),("break_start","2026-11-06T12:00:00-04:00"),("break_end","2026-11-06T13:00:00-04:00"),("clock_out","2026-11-06T18:20:00-04:00")]:
   TimeEntry.objects.create(company=self.company,employee=self.employee,event_type=event,occurred_at=at)
  response=self.client.get(f"/api/companies/{self.company.id}/attendance/daily-summary/?date=2026-11-06")
  self.assertEqual(response.status_code,200)
  row=response.data["employees"][0]
  self.assertEqual(row["worked_minutes"],540)
  self.assertEqual(row["delay_minutes"],10)
  self.assertEqual(row["overtime_minutes"],60)
 def test_overnight_shift_uses_next_morning_clock_out(self):
  from .models import TimeEntry,WorkSchedule
  schedule=WorkSchedule.objects.create(company=self.company,name="Noturno",schedule_type="fixed",start_time="19:00",end_time="07:00",daily_work_minutes=720)
  self.employee.work_schedule=schedule
  self.employee.save(update_fields=["work_schedule"])
  TimeEntry.objects.create(company=self.company,employee=self.employee,event_type="clock_in",occurred_at="2026-11-06T19:00:00-04:00")
  TimeEntry.objects.create(company=self.company,employee=self.employee,event_type="clock_out",occurred_at="2026-11-07T07:00:00-04:00")
  response=self.client.get(f"/api/companies/{self.company.id}/attendance/daily-summary/?date=2026-11-06")
  self.assertEqual(response.status_code,200)
  row=response.data["employees"][0]
  self.assertEqual(row["worked_minutes"],720)
  self.assertEqual(row["expected_minutes"],720)
  self.assertFalse(row["incomplete"])

 def test_daily_attendance_can_be_closed_once(self):
  url=f"/api/companies/{self.company.id}/attendance/daily-summary/"
  response=self.client.post(url,{"date":"2026-11-06","notes":"Conferido pelo RH"},format="json")
  self.assertEqual(response.status_code,200)
  self.assertTrue(response.data["closed"])
  again=self.client.post(url,{"date":"2026-11-06"},format="json")
  self.assertTrue(again.data["already_closed"])
  summary=self.client.get(url,{"date":"2026-11-06"})
  self.assertTrue(summary.data["closed"])

 def test_closed_overnight_shift_rejects_next_morning_punch(self):
  from .models import AttendanceClosure,TimeEntry,WorkSchedule
  schedule=WorkSchedule.objects.create(company=self.company,name="Noturno fechado",start_time="19:00",end_time="07:00",daily_work_minutes=720)
  self.employee.work_schedule=schedule
  self.employee.save(update_fields=["work_schedule"])
  AttendanceClosure.objects.create(company=self.company,attendance_date="2026-11-06",closed_by=self.user)
  response=self.client.post(self.url,self.payload(event_type="clock_out",occurred_at="2026-11-07T07:00:00-04:00"),format="json")
  self.assertEqual(response.status_code,400)

 def test_closed_day_rejects_new_time_entries(self):
  from .models import AttendanceClosure
  AttendanceClosure.objects.create(company=self.company,attendance_date="2026-11-06",closed_by=self.user)
  response=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(response.status_code,400)


class TimeBankAndMonthlyReportTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Banco",document="33444555000180")
  self.user=User.objects.create_user(username="rh-banco",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="B-001",full_name="Pessoa Banco",daily_work_minutes=480)
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.adjustment_url=f"/api/companies/{self.company.id}/time-bank-adjustments/"
  self.report_url=f"/api/companies/{self.company.id}/attendance/monthly-summary/?month=2026-11"
 def test_monthly_report_sums_complete_days_and_adjustments(self):
  from .models import TimeEntry,TimeBankAdjustment
  for event,at in [("clock_in","2026-11-06T08:00:00-04:00"),("clock_out","2026-11-06T17:00:00-04:00")]:
   TimeEntry.objects.create(company=self.company,employee=self.employee,event_type=event,occurred_at=at)
  TimeBankAdjustment.objects.create(company=self.company,employee=self.employee,adjustment_date="2026-11-06",minutes=30,reason="Compensação autorizada",created_by=self.user)
  response=self.client.get(self.report_url)
  self.assertEqual(response.status_code,200)
  row=response.data["employees"][0]
  self.assertEqual(row["worked_minutes"],540)
  self.assertEqual(row["expected_minutes"],480)
  self.assertEqual(row["bank_balance_minutes"],90)
  self.assertEqual(row["complete_days"],1)
 def test_monthly_report_sums_delay_and_overtime_from_complete_days(self):
  from .models import TimeEntry
  for event,at in [("clock_in","2026-11-06T08:20:00-04:00"),("clock_out","2026-11-06T18:20:00-04:00")]:
   TimeEntry.objects.create(company=self.company,employee=self.employee,event_type=event,occurred_at=at)
  response=self.client.get(self.report_url)
  self.assertEqual(response.status_code,200)
  row=response.data["employees"][0]
  self.assertEqual(row["delay_minutes"],10)
  self.assertEqual(row["overtime_minutes"],120)
  self.assertEqual(row["worked_minutes"],600)

 def test_incomplete_day_does_not_add_monthly_delay_or_overtime(self):
  from .models import TimeEntry
  TimeEntry.objects.create(company=self.company,employee=self.employee,event_type="clock_in",occurred_at="2026-11-06T09:00:00-04:00")
  response=self.client.get(self.report_url)
  self.assertEqual(response.status_code,200)
  row=response.data["employees"][0]
  self.assertEqual(row["incomplete_days"],1)
  self.assertEqual(row["delay_minutes"],0)
  self.assertEqual(row["overtime_minutes"],0)

 def test_monthly_report_groups_overnight_exit_with_shift_start_date(self):
  from .models import TimeEntry,WorkSchedule
  schedule=WorkSchedule.objects.create(company=self.company,name="Noturno mensal",schedule_type="fixed",start_time="19:00",end_time="07:00",daily_work_minutes=720)
  self.employee.work_schedule=schedule
  self.employee.save(update_fields=["work_schedule"])
  TimeEntry.objects.create(company=self.company,employee=self.employee,event_type="clock_in",occurred_at="2026-11-06T19:00:00-04:00")
  TimeEntry.objects.create(company=self.company,employee=self.employee,event_type="clock_out",occurred_at="2026-11-07T07:00:00-04:00")
  response=self.client.get(self.report_url)
  self.assertEqual(response.status_code,200)
  row=response.data["employees"][0]
  self.assertEqual(row["worked_minutes"],720)
  self.assertEqual(row["expected_minutes"],720)
  self.assertEqual(row["complete_days"],1)

 def test_hr_can_create_adjustment_and_foreign_employee_is_rejected(self):
  response=self.client.post(self.adjustment_url,{"employee":self.employee.id,"adjustment_date":"2026-11-06","minutes":45,"reason":"Ajuste autorizado"},format="json")
  self.assertEqual(response.status_code,201)
  other=Company.objects.create(name="Empresa Externa Banco",document="33444555000181")
  foreign=Employee.objects.create(company=other,employee_number="EXT-1",full_name="Externo")
  rejected=self.client.post(self.adjustment_url,{"employee":foreign.id,"adjustment_date":"2026-11-06","minutes":45,"reason":"Teste"},format="json")
  self.assertEqual(rejected.status_code,400)
 def test_zero_adjustment_is_rejected(self):
  response=self.client.post(self.adjustment_url,{"employee":self.employee.id,"adjustment_date":"2026-11-06","minutes":0,"reason":"Ajuste zero"},format="json")
  self.assertEqual(response.status_code,400)


class WorkScheduleTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Escalas",document="44555666000180")
  self.user=User.objects.create_user(username="rh-escala",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.schedules_url=f"/api/companies/{self.company.id}/work-schedules/"
  self.employee_url=f"/api/companies/{self.company.id}/employees/"
 def test_hr_can_create_12x36_schedule(self):
  response=self.client.post(self.schedules_url,{"name":"Plantão 12x36","schedule_type":"12x36","start_time":"07:00","end_time":"19:00","break_minutes":60,"daily_work_minutes":660,"tolerance_minutes":10,"cycle_work_days":1,"cycle_rest_days":1},format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["schedule_type"],"12x36")
 def test_employee_can_be_assigned_to_12x36_schedule_with_anchor(self):
  from .models import WorkSchedule
  schedule=WorkSchedule.objects.create(company=self.company,name="Plantão",schedule_type="12x36",start_time="07:00",end_time="19:00",daily_work_minutes=660)
  response=self.client.post(self.employee_url,{"employee_number":"12-36","full_name":"Pessoa Plantão","hire_date":"2026-01-01","weekly_hours":"36","work_schedule":schedule.id,"schedule_cycle_anchor":"2026-11-06"},format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["work_schedule"],schedule.id)
 def test_12x36_cycle_changes_expected_workdays(self):
  from .models import WorkSchedule
  schedule=WorkSchedule.objects.create(company=self.company,name="Ciclo 12x36",schedule_type="12x36",start_time="07:00",end_time="19:00",daily_work_minutes=660)
  employee=Employee.objects.create(company=self.company,employee_number="C-001",full_name="Pessoa Ciclo",work_schedule=schedule,schedule_cycle_anchor="2026-11-06",daily_work_minutes=480)
  friday=self.client.get(f"/api/companies/{self.company.id}/attendance/daily-summary/?date=2026-11-06")
  saturday=self.client.get(f"/api/companies/{self.company.id}/attendance/daily-summary/?date=2026-11-07")
  self.assertEqual(friday.status_code,200)
  self.assertEqual(friday.data["employees"][0]["expected_minutes"],660)
  self.assertTrue(friday.data["employees"][0]["scheduled"])
  self.assertEqual(saturday.data["employees"][0]["expected_minutes"],0)
  self.assertFalse(saturday.data["employees"][0]["scheduled"])
  self.assertEqual(saturday.data["employees"][0]["status"],"Folga programada")
 def test_foreign_company_schedule_cannot_be_assigned(self):
  from .models import WorkSchedule
  other=Company.objects.create(name="Outra Empresa Escalas",document="44555666000181")
  schedule=WorkSchedule.objects.create(company=other,name="Escala externa")
  response=self.client.post(self.employee_url,{"employee_number":"EXT","full_name":"Pessoa Externa","hire_date":"2026-01-01","work_schedule":schedule.id},format="json")
  self.assertEqual(response.status_code,400)


class EmployeeScheduleHistoryTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Histórico",document="55666777000180")
  self.user=User.objects.create_user(username="rh-historico",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.employee=Employee.objects.create(company=self.company,employee_number="H-001",full_name="Pessoa Histórico")
  self.schedule=WorkSchedule.objects.create(company=self.company,name="Comercial")
 def test_employee_creation_records_assigned_schedule(self):
  response=self.client.post(f"/api/companies/{self.company.id}/employees/",{
   "employee_number":"H-002","full_name":"Pessoa Nova","work_schedule":self.schedule.id
  },format="json")
  self.assertEqual(response.status_code,201)
  employee=Employee.objects.get(employee_number="H-002")
  self.assertTrue(EmployeeScheduleAssignment.objects.filter(employee=employee,schedule=self.schedule).exists())
 def test_schedule_change_is_recorded_and_history_is_company_scoped(self):
  url=f"/api/companies/{self.company.id}/employees/{self.employee.id}/"
  first=self.client.patch(url,{"work_schedule":self.schedule.id},format="json")
  self.assertEqual(first.status_code,200)
  history_url=f"/api/companies/{self.company.id}/employees/{self.employee.id}/schedule-history/"
  history=self.client.get(history_url)
  self.assertEqual(history.status_code,200)
  self.assertEqual(len(history.data),1)
  self.assertEqual(history.data[0]["schedule"],self.schedule.id)
  other=Company.objects.create(name="Outra Empresa Histórico",document="55666777000181")
  foreign=Employee.objects.create(company=other,employee_number="F-1",full_name="Externo")
  denied=self.client.get(f"/api/companies/{self.company.id}/employees/{foreign.id}/schedule-history/")
  self.assertEqual(denied.status_code,200)
  self.assertEqual(denied.data,[])



class EmployeeMonthlyAttendanceDetailTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Espelho",document="55666777000180")
  self.user=User.objects.create_user(username="rh-espelho",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="ESP-01",full_name="Pessoa Espelho",daily_work_minutes=480)
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/employees/{self.employee.id}/attendance/monthly-detail/?month=2026-11"
 def test_detail_lists_daily_marks_and_monthly_totals(self):
  from .models import TimeEntry,TimeBankAdjustment
  for event,at in [("clock_in","2026-11-06T08:20:00-04:00"),("break_start","2026-11-06T12:00:00-04:00"),("break_end","2026-11-06T13:00:00-04:00"),("clock_out","2026-11-06T18:20:00-04:00")]:
   TimeEntry.objects.create(company=self.company,employee=self.employee,event_type=event,occurred_at=at)
  TimeBankAdjustment.objects.create(company=self.company,employee=self.employee,adjustment_date="2026-11-06",minutes=30,reason="Ajuste conferido",created_by=self.user)
  response=self.client.get(self.url)
  self.assertEqual(response.status_code,200)
  day=next(row for row in response.data["days"] if row["date"]=="2026-11-06")
  self.assertEqual(day["worked_minutes"],540)
  self.assertEqual(day["delay_minutes"],10)
  self.assertEqual(day["overtime_minutes"],60)
  self.assertEqual(day["adjustment_minutes"],30)
  self.assertEqual(response.data["totals"]["bank_balance_minutes"],90)
  self.assertEqual(len(response.data["days"]),30)
 def test_incomplete_and_no_punch_days_are_distinguished(self):
  from .models import TimeEntry
  TimeEntry.objects.create(company=self.company,employee=self.employee,event_type="clock_in",occurred_at="2026-11-06T09:00:00-04:00")
  response=self.client.get(self.url)
  days={row["date"]:row for row in response.data["days"]}
  self.assertEqual(days["2026-11-06"]["status"],"Incompleto")
  self.assertEqual(days["2026-11-06"]["delay_minutes"],0)
  self.assertEqual(days["2026-11-09"]["status"],"Sem marcações")
 def test_detail_does_not_expose_another_company_employee(self):
  other=Company.objects.create(name="Outra Empresa Espelho",document="55666777000181")
  foreign=Employee.objects.create(company=other,employee_number="EXT-01",full_name="Pessoa Externa")
  response=self.client.get(f"/api/companies/{self.company.id}/employees/{foreign.id}/attendance/monthly-detail/?month=2026-11")
  self.assertEqual(response.status_code,404)
 def test_overnight_clock_out_is_listed_on_shift_start_date(self):
  from .models import TimeEntry,WorkSchedule
  schedule=WorkSchedule.objects.create(company=self.company,name="Noturno espelho",start_time="19:00",end_time="07:00",daily_work_minutes=720)
  self.employee.work_schedule=schedule
  self.employee.save(update_fields=["work_schedule"])
  TimeEntry.objects.create(company=self.company,employee=self.employee,event_type="clock_in",occurred_at="2026-11-06T19:00:00-04:00")
  TimeEntry.objects.create(company=self.company,employee=self.employee,event_type="clock_out",occurred_at="2026-11-07T07:00:00-04:00")
  response=self.client.get(self.url)
  days={row["date"]:row for row in response.data["days"]}
  self.assertEqual(days["2026-11-06"]["worked_minutes"],720)
  self.assertEqual(days["2026-11-06"]["status"],"Completo")
  self.assertEqual(days["2026-11-07"]["status"],"Folga programada")


class AttendanceReviewTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Conferência",document="33444555000166")
  self.hr=User.objects.create_user(username="rh-conferencia",password="SenhaForte!2026",first_name="Maria RH")
  CompanyMembership.objects.create(company=self.company,user=self.hr,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="P-001",full_name="Pessoa Colaboradora")
  self.client=APIClient()
  self.client.force_authenticate(self.hr)
  self.url=f"/api/companies/{self.company.id}/employees/{self.employee.id}/attendance/monthly-review/?month=2026-10"
 def test_hr_can_confirm_monthly_attendance_review_and_audit_user_time(self):
  response=self.client.post(self.url,{"month":"2026-10","notes":"Conferido pelo RH."},format="json")
  self.assertEqual(response.status_code,201)
  self.assertTrue(response.data["reviewed"])
  self.assertEqual(response.data["reviewed_by"],"Maria RH")
  review=AttendanceReview.objects.get()
  self.assertEqual(review.reviewed_by,self.hr)
  self.assertEqual(review.month,date(2026,10,1))
  self.assertIsNotNone(review.reviewed_at)
 def test_review_is_not_duplicated_for_same_employee_and_month(self):
  first=self.client.post(self.url,{"month":"2026-10"},format="json")
  second=self.client.post(self.url,{"month":"2026-10"},format="json")
  self.assertEqual(first.status_code,201)
  self.assertEqual(second.status_code,200)
  self.assertTrue(second.data["already_reviewed"])
  self.assertEqual(AttendanceReview.objects.count(),1)
 def test_review_is_isolated_by_company(self):
  other=Company.objects.create(name="Outra Empresa",document="55666777000188")
  outsider=Employee.objects.create(company=other,employee_number="X-001",full_name="Pessoa Externa")
  response=self.client.post(f"/api/companies/{self.company.id}/employees/{outsider.id}/attendance/monthly-review/?month=2026-10",{"month":"2026-10"},format="json")
  self.assertEqual(response.status_code,404)
 def test_manager_cannot_confirm_review(self):
  manager=User.objects.create_user(username="gestor")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  response=self.client.post(self.url,{"month":"2026-10"},format="json")
  self.assertEqual(response.status_code,403)


class AuditEventTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Auditoria",document="66777888000199")
  self.hr=User.objects.create_user(username="rh-auditoria",password="SenhaForte!2026",first_name="Ana RH")
  CompanyMembership.objects.create(company=self.company,user=self.hr,role="hr")
  self.client=APIClient()
  self.client.force_authenticate(self.hr)
  self.url=f"/api/companies/{self.company.id}/audit/events/"
 def test_employee_creation_is_recorded_and_visible_to_hr(self):
  response=self.client.post(f"/api/companies/{self.company.id}/employees/",{"employee_number":"AUD-02","full_name":"Novo Colaborador","birth_date":"1990-01-01","hire_date":"2026-01-01","weekly_hours":"40.00"},format="json")
  self.assertEqual(response.status_code,201)
  event=AuditEvent.objects.get(action="employee.created")
  self.assertEqual(event.actor,self.hr)
  self.assertEqual(event.employee.full_name,"Novo Colaborador")
  audit=self.client.get(self.url)
  self.assertEqual(audit.status_code,200)
  self.assertEqual(audit.data["count"],1)
  self.assertEqual(audit.data["results"][0]["actor_name"],"Ana RH")
 def test_audit_is_company_scoped(self):
  other=Company.objects.create(name="Outra Empresa",document="77888999000155")
  foreign_user=User.objects.create_user(username="rh-outra")
  CompanyMembership.objects.create(company=other,user=foreign_user,role="hr")
  AuditEvent.objects.create(company=other,actor=foreign_user,action="employee.created",entity_type="employee",description="Registro externo")
  self.assertEqual(self.client.get(self.url).data["count"],0)
 def test_manager_cannot_read_audit_events(self):
  manager=User.objects.create_user(username="gestor-auditoria")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.get(self.url).status_code,403)


class HRNotificationTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Alertas",document="66778899000122")
  self.user=User.objects.create_user(username="rh-alertas",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="AL-01",full_name="Pessoa Alertada")
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/notifications/"
 def test_generates_vacation_leave_and_incomplete_punch_alerts(self):
  today=timezone.localdate()
  VacationPeriod.objects.create(company=self.company,employee=self.employee,acquisition_start=today-timedelta(days=355),acquisition_end=today+timedelta(days=10),entitlement_days=30)
  LeaveRecord.objects.create(company=self.company,employee=self.employee,kind=LeaveRecord.Kind.VACATION,start_date=today+timedelta(days=5),end_date=today+timedelta(days=10),status=LeaveRecord.Status.APPROVED)
  TimeEntry.objects.create(company=self.company,employee=self.employee,event_type=TimeEntry.EventType.CLOCK_IN,occurred_at=timezone.now())
  response=self.client.get(self.url)
  self.assertEqual(response.status_code,200)
  categories={item["category"] for item in response.data["results"]}
  self.assertIn("vacation_period",categories)
  self.assertIn("upcoming_leave",categories)
  self.assertIn("incomplete_punch",categories)
  self.assertEqual(response.data["unread_count"],3)
 def test_generates_training_pending_and_expiry_notifications(self):
  today=timezone.localdate()
  requirement=EmployeeTrainingRequirement.objects.create(company=self.company,course_name="Segurança no Trabalho",workload_hours=8,validity_months=12,due_soon_days=45,created_by=self.user)
  response=self.client.get(self.url)
  self.assertEqual(response.status_code,200)
  notification=HRNotification.objects.get(company=self.company,unique_key=f"training-requirement:{requirement.id}:employee:{self.employee.id}")
  self.assertEqual(notification.category,"training_compliance")
  self.assertIn("pendente",notification.title.lower())
  EmployeeTraining.objects.create(company=self.company,employee=self.employee,course_name="Segurança no Trabalho",start_date=today-timedelta(days=335),end_date=today-timedelta(days=335),status=EmployeeTraining.Status.COMPLETED,created_by=self.user)
  response=self.client.get(self.url)
  self.assertEqual(response.status_code,200)
  notification.refresh_from_db()
  self.assertIn("vencimento",notification.title.lower())
  self.assertTrue(notification.is_active)
 def test_management_command_refreshes_notifications_without_api_request(self):
  requirement=EmployeeTrainingRequirement.objects.create(company=self.company,course_name="Integração de Segurança",workload_hours=4,created_by=self.user)
  call_command("refresh_hr_notifications",verbosity=0)
  notification=HRNotification.objects.get(company=self.company,unique_key=f"training-requirement:{requirement.id}:employee:{self.employee.id}")
  self.assertEqual(notification.category,"training_compliance")
  self.assertIn("pendente",notification.title.lower())
  self.assertTrue(notification.is_active)

 def test_notification_can_be_marked_read_and_all_marked_read(self):
  notification=HRNotification.objects.create(company=self.company,category="pending_review",unique_key="review:1",title="Conferência pendente",message="Verificar espelho")
  response=self.client.post(self.url,{"id":notification.id},format="json")
  self.assertEqual(response.status_code,200)
  notification.refresh_from_db()
  self.assertTrue(notification.is_read)
  HRNotification.objects.create(company=self.company,category="pending_review",unique_key="review:2",title="Outra conferência",message="Verificar espelho")
  self.assertEqual(self.client.post(self.url,{"mark_all":True},format="json").status_code,200)
  self.assertFalse(HRNotification.objects.filter(company=self.company,is_active=True,is_read=False).exists())
 def test_notifications_are_isolated_by_company(self):
  other=Company.objects.create(name="Outra Empresa Alertas",document="88778899000144")
  foreign_user=User.objects.create_user(username="rh-alertas-outra")
  CompanyMembership.objects.create(company=other,user=foreign_user,role="hr")
  HRNotification.objects.create(company=other,category="pending_review",unique_key="other:1",title="Privado",message="Não deve aparecer")
  response=self.client.get(self.url)
  self.assertEqual(response.data["count"],0)
 def test_manager_cannot_access_hr_notifications(self):
  manager=User.objects.create_user(username="gestor-alertas")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.get(self.url).status_code,403)


class EmployeeDocumentTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Documentos",document="55444555000188")
  self.user=User.objects.create_user(username="rh-documentos",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="DOC-01",full_name="Pessoa Documento")
  self.client=APIClient(); self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/documents/"
 def file(self,name="contrato.pdf",content=b"%PDF-1.4 test",content_type="application/pdf"):
  return SimpleUploadedFile(name,content,content_type=content_type)
 def test_hr_can_upload_and_list_private_document(self):
  response=self.client.post(self.url,{"employee":self.employee.id,"category":"contract","title":"Contrato de trabalho","issued_at":"2026-01-01","expires_at":"2027-01-01","file":self.file()},format="multipart")
  self.assertEqual(response.status_code,201,response.data)
  self.assertEqual(response.data["employee_name"],self.employee.full_name)
  self.assertIn("/download/",response.data["download_url"])
  listed=self.client.get(self.url)
  self.assertEqual(listed.status_code,200); self.assertEqual(len(listed.data),1)
 def test_document_download_requires_membership_and_is_company_scoped(self):
  upload=self.client.post(self.url,{"employee":self.employee.id,"title":"Documento","file":self.file()},format="multipart")
  self.assertEqual(upload.status_code,201,upload.data)
  download=self.client.get(upload.data["download_url"].replace("http://testserver",""))
  self.assertEqual(download.status_code,200)
  other=Company.objects.create(name="Outra Empresa Docs",document="55444555000189")
  outsider=User.objects.create_user(username="rh-docs-outro")
  CompanyMembership.objects.create(company=other,user=outsider,role="hr")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.client.get(f"/api/companies/{self.company.id}/documents/").status_code,404)
 def test_document_rejects_foreign_employee_invalid_dates_and_large_file(self):
  other=Company.objects.create(name="Empresa Estrangeira",document="55444555000190")
  foreign=Employee.objects.create(company=other,employee_number="F-1",full_name="Pessoa Externa")
  response=self.client.post(self.url,{"employee":foreign.id,"title":"Documento","file":self.file()},format="multipart")
  self.assertEqual(response.status_code,400)
  response=self.client.post(self.url,{"employee":self.employee.id,"title":"Documento","issued_at":"2026-12-01","expires_at":"2026-11-01","file":self.file()},format="multipart")
  self.assertEqual(response.status_code,400)
  huge=SimpleUploadedFile("grande.pdf",b"x"*(10*1024*1024+1),content_type="application/pdf")
  response=self.client.post(self.url,{"employee":self.employee.id,"title":"Documento","file":huge},format="multipart")
  self.assertEqual(response.status_code,400)
 def test_manager_cannot_list_or_download_documents(self):
  manager=User.objects.create_user(username="gestor-docs")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.get(self.url).status_code,403)


class EmployeeAdmissionTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Admissão",document="66555444000199",active_employee_limit=1)
  self.user=User.objects.create_user(username="rh-admissao",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.client=APIClient(); self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/admissions/"
 def payload(self,**extra):
  data={"full_name":"Nova Pessoa","employee_number":"ADM-001","job_title":"Analista","planned_hire_date":"2026-11-10","weekly_hours":"40.00","required_documents":[]}
  data.update(extra); return data
 def test_create_admission_does_not_create_active_employee(self):
  response=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(response.status_code,201,response.data)
  self.assertEqual(Employee.objects.filter(company=self.company).count(),0)
  self.assertEqual(response.data["status"],"ready")
 def test_finalize_creates_employee_once_and_records_admission(self):
  created=self.client.post(self.url,self.payload(),format="json")
  response=self.client.post(f"{self.url}{created.data['id']}/finalize/",{},format="json")
  self.assertEqual(response.status_code,201,response.data)
  employee=Employee.objects.get(company=self.company,employee_number="ADM-001")
  self.assertTrue(employee.is_active)
  self.assertEqual(response.data["employee_id"],employee.id)
  again=self.client.post(f"{self.url}{created.data['id']}/finalize/",{},format="json")
  self.assertEqual(again.status_code,200)
  self.assertEqual(Employee.objects.filter(company=self.company).count(),1)
 def test_required_documents_block_finalization(self):
  created=self.client.post(self.url,self.payload(required_documents=["identity","contract"]),format="json")
  response=self.client.post(f"{self.url}{created.data['id']}/finalize/",{},format="json")
  self.assertEqual(response.status_code,400)
  self.assertEqual(Employee.objects.filter(company=self.company).count(),0)
 def test_starter_limit_is_enforced_when_finalizing(self):
  Employee.objects.create(company=self.company,employee_number="EXIST-1",full_name="Ativo")
  created=self.client.post(self.url,self.payload(),format="json")
  response=self.client.post(f"{self.url}{created.data['id']}/finalize/",{},format="json")
  self.assertEqual(response.status_code,400)
  self.assertIn("limit",response.data)
 def test_admission_is_company_scoped_and_manager_forbidden(self):
  other=Company.objects.create(name="Outra Empresa Admissão",document="66555444000270")
  outsider=User.objects.create_user(username="rh-admissao-outro")
  CompanyMembership.objects.create(company=other,user=outsider,role="hr")
  created=self.client.post(self.url,self.payload(),format="json")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.client.get(self.url).status_code,404)
  manager=User.objects.create_user(username="gestor-admissao")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.get(self.url).status_code,403)


class EmployeeAdmissionDocumentTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Admissão Docs",document="77555444000190")
  self.user=User.objects.create_user(username="rh-admissao-docs",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.client=APIClient(); self.client.force_authenticate(self.user)
  self.admission=EmployeeAdmission.objects.create(company=self.company,created_by=self.user,full_name="Candidata Documento",employee_number="ADM-DOC",job_title="Analista",planned_hire_date="2026-11-10",required_documents=["identity","address"])
  self.url=f"/api/companies/{self.company.id}/admissions/{self.admission.id}/documents/"
 def file(self):
  return SimpleUploadedFile("identidade.pdf",b"%PDF-1.4 identidade",content_type="application/pdf")
 def test_upload_admission_document_clears_pending_requirement(self):
  response=self.client.post(self.url,{"category":"identity","title":"RG da candidata","file":self.file()},format="multipart")
  self.assertEqual(response.status_code,201,response.data)
  self.admission.refresh_from_db()
  self.assertEqual(self.admission.required_documents,["address"])
  self.assertEqual(self.admission.status,EmployeeAdmission.Status.PENDING)
  self.assertEqual(EmployeeDocument.objects.filter(admission=self.admission).count(),1)
 def test_admission_documents_are_transferred_to_employee_on_finalize(self):
  self.client.post(self.url,{"category":"identity","title":"RG da candidata","file":self.file()},format="multipart")
  self.client.post(self.url,{"category":"address","title":"Comprovante de endereço","file":self.file()},format="multipart")
  response=self.client.post(f"/api/companies/{self.company.id}/admissions/{self.admission.id}/finalize/",{},format="json")
  self.assertEqual(response.status_code,201,response.data)
  employee=Employee.objects.get(pk=response.data["employee_id"])
  document=EmployeeDocument.objects.get(title="RG da candidata")
  self.assertEqual(document.employee,employee)
  self.assertEqual(document.admission,self.admission)
 def test_admission_document_endpoint_is_tenant_scoped(self):
  other=Company.objects.create(name="Empresa Outra Admissão Docs",document="77555444000191")
  outsider=User.objects.create_user(username="rh-outra-admissao-docs")
  CompanyMembership.objects.create(company=other,user=outsider,role="hr")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.client.get(self.url).status_code,404)


class EmployeeAdmissionHistoryTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Histórico Admissão",document="77555444000192")
  self.user=User.objects.create_user(username="rh-historico-admissao")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.admission=EmployeeAdmission.objects.create(company=self.company,created_by=self.user,full_name="Pessoa Histórico")
  self.client=APIClient(); self.client.force_authenticate(self.user)
 def test_history_returns_only_events_for_selected_admission(self):
  from .models import AuditEvent
  AuditEvent.objects.create(company=self.company,actor=self.user,action="admission.created",entity_type="employee_admission",entity_id=str(self.admission.id),description="Admissão criada")
  AuditEvent.objects.create(company=self.company,actor=self.user,action="employee.updated",entity_type="employee",entity_id="123",description="Outro evento")
  response=self.client.get(f"/api/companies/{self.company.id}/admissions/{self.admission.id}/history/")
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.data),1)
  self.assertEqual(response.data[0]["description"],"Admissão criada")


class EmployeeSeparationTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Desligamento",document="88765432000190")
  self.user=User.objects.create_user(username="rh-desligamento",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="D-001",full_name="Colaborador Desligamento",hire_date=date(2024,1,1))
  self.client=APIClient(); self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/separations/"
 def payload(self,**extra):
  data={"employee":self.employee.id,"reason":"resignation","request_date":"2026-11-01","planned_last_working_day":"2026-11-10","checklist":[{"key":"equipment","label":"Devolução de equipamentos","done":True},{"key":"access","label":"Revogação de acessos","done":True}]}
  data.update(extra); return data
 def test_create_separation_and_prevent_duplicate_open_process(self):
  first=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(first.status_code,201,first.data)
  second=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(second.status_code,400)
 def test_complete_separation_inactivates_employee_and_preserves_history(self):
  LeaveRecord.objects.create(company=self.company,employee=self.employee,kind="other",start_date=date(2026,1,1),end_date=date(2026,1,2))
  created=self.client.post(self.url,self.payload(termination_date="2026-11-10"),format="json")
  self.assertEqual(created.status_code,201,created.data)
  row=EmployeeSeparation.objects.get(pk=created.data["id"])
  row.status="in_review"
  row.homologation_checklist=[{"key":"documents","label":"Documentos","done":True},{"key":"financial","label":"Financeiro","done":True},{"key":"benefits","label":"Benefícios","done":True}]
  row.save()
  EmployeeDocument.objects.create(company=self.company,employee=self.employee,separation=row,category="termination",title="Termo rescisório",file=SimpleUploadedFile("termo.pdf",b"%PDF-1.4 documento",content_type="application/pdf"),original_filename="termo.pdf",content_type="application/pdf",file_size=18,uploaded_by=self.user)
  approved=self.client.post(f"{self.url}{created.data['id']}/approve/",{},format="json")
  self.assertEqual(approved.status_code,200,approved.data)
  response=self.client.post(f"{self.url}{created.data['id']}/complete/",{},format="json")
  self.assertEqual(response.status_code,200,response.data)
  self.employee.refresh_from_db()
  self.assertFalse(self.employee.is_active)
  self.assertEqual(self.employee.leave_records.count(),1)
  self.assertEqual(EmployeeSeparation.objects.get(pk=created.data["id"]).status,"completed")
 def test_completion_requires_date_and_all_checklist_items(self):
  created=self.client.post(self.url,self.payload(termination_date=None,checklist=[{"key":"equipment","label":"Devolver equipamentos","done":False}]),format="json")
  self.assertEqual(created.status_code,201,created.data)
  response=self.client.post(f"{self.url}{created.data['id']}/complete/",{},format="json")
  self.assertEqual(response.status_code,400)
  self.employee.refresh_from_db(); self.assertTrue(self.employee.is_active)
 def test_separation_is_tenant_scoped(self):
  other=Company.objects.create(name="Outra Empresa Desligamento",document="88765432000191")
  outsider=User.objects.create_user(username="rh-outro-desligamento")
  CompanyMembership.objects.create(company=other,user=outsider,role="hr")
  created=self.client.post(self.url,self.payload(),format="json")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.client.get(self.url).status_code,404)
  self.assertEqual(self.client.get(f"{self.url}{created.data['id']}/").status_code,404)
 def test_manager_cannot_manage_separations(self):
  manager=User.objects.create_user(username="gestor-desligamento")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.get(self.url).status_code,403)


class EmployeeSeparationDocumentTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Arquivos Rescisórios",document="99887766000190")
  self.user=User.objects.create_user(username="rh-arquivos-rescisorios")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="RES-001",full_name="Pessoa Rescisão")
  self.separation=EmployeeSeparation.objects.create(company=self.company,employee=self.employee,responsible=self.user,request_date=date(2026,11,1),checklist=[])
  self.client=APIClient();self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/separations/{self.separation.id}/documents/"
 def file(self): return SimpleUploadedFile("termo.pdf",b"%PDF-1.4 termo de rescisao",content_type="application/pdf")
 def test_upload_and_list_separation_document(self):
  response=self.client.post(self.url,{"title":"Termo de rescisão","file":self.file()},format="multipart")
  self.assertEqual(response.status_code,201,response.data)
  document=EmployeeDocument.objects.get(pk=response.data["id"])
  self.assertEqual(document.employee,self.employee)
  self.assertEqual(document.separation,self.separation)
  self.assertEqual(document.category,EmployeeDocument.Category.TERMINATION)
  self.assertEqual(self.client.get(self.url).data[0]["id"],document.id)
 def test_cannot_upload_to_closed_separation(self):
  self.separation.status=EmployeeSeparation.Status.COMPLETED;self.separation.save()
  response=self.client.post(self.url,{"title":"Termo","file":self.file()},format="multipart")
  self.assertEqual(response.status_code,400)
 def test_separation_document_endpoint_is_tenant_scoped(self):
  other=Company.objects.create(name="Empresa Isolada Rescisão",document="99887766000191")
  outsider=User.objects.create_user(username="rh-isolado-rescisao")
  CompanyMembership.objects.create(company=other,user=outsider,role="hr")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.client.get(self.url).status_code,404)


class EmployeeSeparationHomologationTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Homologação",document="88765432000192")
  self.user=User.objects.create_user(username="rh-homologacao",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="H-001",full_name="Pessoa Homologação")
  self.client=APIClient();self.client.force_authenticate(self.user)
  self.base=f"/api/companies/{self.company.id}/separations/"
 def create(self):
  return self.client.post(self.base,{"employee":self.employee.id,"reason":"resignation","request_date":"2026-11-01","termination_date":"2026-11-05","checklist":[{"key":"equipment","label":"Devolução de equipamentos","done":True}]},format="json")
 def test_homologation_requires_all_checks_and_records_approver(self):
  created=self.create();self.assertEqual(created.status_code,201,created.data)
  row=EmployeeSeparation.objects.get(pk=created.data["id"]);row.status="in_review"
  row.homologation_checklist=[{"key":"documents","label":"Documentos","done":True},{"key":"financial","label":"Financeiro","done":True},{"key":"benefits","label":"Benefícios","done":True}];row.save()
  EmployeeDocument.objects.create(company=self.company,employee=self.employee,separation=row,category="termination",title="Termo rescisório",file=SimpleUploadedFile("termo.pdf",b"%PDF-1.4 documento",content_type="application/pdf"),original_filename="termo.pdf",content_type="application/pdf",file_size=18,uploaded_by=self.user)
  url=f"{self.base}{created.data['id']}/approve/"
  approved=self.client.post(url,{"notes":"Conferência concluída"},format="json")
  self.assertEqual(approved.status_code,200,approved.data)
  row.refresh_from_db();self.assertEqual(row.approved_by,self.user);self.assertIsNotNone(row.approved_at);self.assertEqual(row.approval_notes,"Conferência concluída")
 def test_approval_rejects_pending_financial_check(self):
  created=self.create();row=EmployeeSeparation.objects.get(pk=created.data["id"]);row.status="in_review"
  row.homologation_checklist=[{"key":"documents","label":"Documentos","done":True},{"key":"financial","label":"Financeiro","done":False},{"key":"benefits","label":"Benefícios","done":True}];row.save()
  response=self.client.post(f"{self.base}{row.id}/approve/",{},format="json")
  self.assertEqual(response.status_code,400)
  row.refresh_from_db();self.assertIsNone(row.approved_at)
 def test_completion_requires_homologation(self):
  created=self.create()
  response=self.client.post(f"{self.base}{created.data['id']}/complete/",{},format="json")
  self.assertEqual(response.status_code,400)
  self.employee.refresh_from_db();self.assertTrue(self.employee.is_active)
 def test_manager_cannot_approve(self):
  created=self.create();manager=User.objects.create_user(username="gestor-homologacao")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager");self.client.force_authenticate(manager)
  response=self.client.post(f"{self.base}{created.data['id']}/approve/",{},format="json")
  self.assertEqual(response.status_code,403)

 def test_final_report_requires_homologation(self):
  created=self.create()
  response=self.client.get(f"{self.base}{created.data['id']}/report/")
  self.assertEqual(response.status_code,400)
 def test_final_report_contains_checklists_documents_and_history(self):
  created=self.create();row=EmployeeSeparation.objects.get(pk=created.data["id"]);row.status="in_review"
  row.homologation_checklist=[{"key":"documents","label":"Documentos","done":True},{"key":"financial","label":"Financeiro","done":True},{"key":"benefits","label":"Benefícios","done":True}];row.save()
  EmployeeDocument.objects.create(company=self.company,employee=self.employee,separation=row,category="termination",title="Termo rescisório",file=SimpleUploadedFile("termo.pdf",b"%PDF-1.4 documento",content_type="application/pdf"),original_filename="termo.pdf",content_type="application/pdf",file_size=18,uploaded_by=self.user)
  approved=self.client.post(f"{self.base}{row.id}/approve/",{"notes":"Conferido pelo RH"},format="json")
  self.assertEqual(approved.status_code,200,approved.data)
  response=self.client.get(f"{self.base}{row.id}/report/")
  self.assertEqual(response.status_code,200,response.data)
  self.assertEqual(response.data["employee"]["name"],self.employee.full_name)
  self.assertEqual(response.data["separation"]["approved_by"],self.user.get_username())
  self.assertEqual(response.data["documents"][0]["filename"],"termo.pdf")
  self.assertTrue(response.data["checklist"][0]["done"])
  self.assertTrue(any("Homologação final aprovada" in event["description"] for event in response.data["history"]))
 def test_final_report_is_tenant_scoped(self):
  created=self.create();other=Company.objects.create(name="Empresa sem acesso",document="77665544000193")
  outsider=User.objects.create_user(username="rh-relatorio-isolado")
  CompanyMembership.objects.create(company=other,user=outsider,role="hr");self.client.force_authenticate(outsider)
  response=self.client.get(f"{self.base}{created.data['id']}/report/")
  self.assertEqual(response.status_code,404)

 def prepare_approved_separation(self):
  created=self.create();self.assertEqual(created.status_code,201,created.data)
  row=EmployeeSeparation.objects.get(pk=created.data["id"]);row.status="in_review"
  row.homologation_checklist=[{"key":"documents","label":"Documentos","done":True},{"key":"financial","label":"Financeiro","done":True},{"key":"benefits","label":"Benefícios","done":True}];row.save()
  EmployeeDocument.objects.create(company=self.company,employee=self.employee,separation=row,category="termination",title="Termo rescisório",file=SimpleUploadedFile("termo.pdf",b"%PDF-1.4 documento",content_type="application/pdf"),original_filename="termo.pdf",content_type="application/pdf",file_size=18,uploaded_by=self.user)
  approved=self.client.post(f"{self.base}{row.id}/approve/",{"notes":"Conferido pelo RH"},format="json")
  self.assertEqual(approved.status_code,200,approved.data)
  return row
 def test_signing_records_authenticated_user_time_and_hash(self):
  row=self.prepare_approved_separation()
  response=self.client.post(f"{self.base}{row.id}/sign/",{},format="json")
  self.assertEqual(response.status_code,201,response.data)
  signature=EmployeeSeparationSignature.objects.get(separation=row)
  self.assertEqual(signature.signer,self.user)
  self.assertEqual(signature.signer_role,"hr")
  self.assertEqual(len(signature.report_hash),64)
  self.assertTrue(response.data["signature"]["integrity_valid"])
  report=self.client.get(f"{self.base}{row.id}/report/")
  self.assertTrue(report.data["signature"]["integrity_valid"])
  self.assertEqual(report.data["signature"]["signer_name"],self.user.get_username())
 def test_signature_is_idempotent_and_locks_process_changes(self):
  row=self.prepare_approved_separation()
  first=self.client.post(f"{self.base}{row.id}/sign/",{},format="json")
  self.assertEqual(first.status_code,201,first.data)
  second=self.client.post(f"{self.base}{row.id}/sign/",{},format="json")
  self.assertEqual(second.status_code,200,second.data)
  self.assertTrue(second.data["already_signed"])
  changed=self.client.patch(f"{self.base}{row.id}/",{"notes":"Alteração posterior"},format="json")
  self.assertEqual(changed.status_code,400)
  self.assertEqual(EmployeeSeparationSignature.objects.filter(separation=row).count(),1)
 def test_signed_report_documents_cannot_be_deleted(self):
  row=self.prepare_approved_separation()
  self.client.post(f"{self.base}{row.id}/sign/",{},format="json")
  document=EmployeeDocument.objects.get(separation=row)
  response=self.client.delete(f"/api/companies/{self.company.id}/documents/{document.id}/")
  self.assertEqual(response.status_code,400)
  self.assertTrue(EmployeeDocument.objects.filter(pk=document.id).exists())


class EmployeeTrainingApiTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Treinamentos",document="55443322000191")
  self.user=User.objects.create_user(username="rh-treinamento",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="TR-001",full_name="Pessoa Treinamento")
  self.client=APIClient();self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/trainings/"
 def payload(self,employee=None):
  return {"employee":employee or self.employee.id,"course_name":"Segurança no Trabalho","provider":"Instituto Exemplo","training_type":"mandatory","start_date":"2026-11-10","end_date":"2026-11-11","workload_hours":"8.00","notes":"Treinamento anual"}
 def test_create_and_list_training_for_company(self):
  created=self.client.post(self.url,self.payload(),format="json")
  self.assertEqual(created.status_code,201,created.data)
  self.assertEqual(created.data["employee_name"],self.employee.full_name)
  self.assertEqual(self.client.get(self.url).data[0]["course_name"],"Segurança no Trabalho")
  self.assertTrue(AuditEvent.objects.filter(company=self.company,action="training.created").exists())
 def test_training_rejects_employee_from_another_company(self):
  other=Company.objects.create(name="Outra Empresa",document="55443322000192")
  outsider=Employee.objects.create(company=other,employee_number="OUT-1",full_name="Pessoa Externa")
  response=self.client.post(self.url,self.payload(outsider.id),format="json")
  self.assertEqual(response.status_code,400)
 def test_training_rejects_invalid_dates_and_negative_hours(self):
  data=self.payload();data["end_date"]="2026-11-09"
  self.assertEqual(self.client.post(self.url,data,format="json").status_code,400)
  data=self.payload();data["workload_hours"]="-1"
  self.assertEqual(self.client.post(self.url,data,format="json").status_code,400)
 def test_manager_cannot_access_training_records(self):
  manager=User.objects.create_user(username="gestor-treinamento")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.get(self.url).status_code,403)
 def test_completed_training_cannot_be_deleted(self):
  created=self.client.post(self.url,self.payload(),format="json")
  item=EmployeeTraining.objects.get(pk=created.data["id"]);item.status=EmployeeTraining.Status.COMPLETED;item.save()
  response=self.client.delete(f"{self.url}{item.id}/")
  self.assertEqual(response.status_code,400)
  self.assertTrue(EmployeeTraining.objects.filter(pk=item.id).exists())

 def test_upload_and_list_training_certificate(self):
  created=self.client.post(self.url,self.payload(),format="json")
  training_id=created.data["id"]
  upload=SimpleUploadedFile("certificado.pdf",b"%PDF-1.4 certificado",content_type="application/pdf")
  response=self.client.post(f"{self.url}{training_id}/documents/",{"title":"Certificado de conclusão","description":"Documento emitido pelo instrutor","file":upload},format="multipart")
  self.assertEqual(response.status_code,201,response.data)
  self.assertEqual(response.data["training"],training_id)
  self.assertEqual(response.data["category"],EmployeeDocument.Category.EDUCATION)
  listed=self.client.get(f"{self.url}{training_id}/documents/")
  self.assertEqual(listed.status_code,200)
  self.assertEqual(len(listed.data),1)
  self.assertTrue(AuditEvent.objects.filter(company=self.company,action="training.certificate_uploaded").exists())
 def test_certificate_endpoint_does_not_expose_other_company_training(self):
  other=Company.objects.create(name="Outra Empresa",document="55443322000193")
  outsider=Employee.objects.create(company=other,employee_number="OUT-2",full_name="Pessoa Externa")
  foreign_training=EmployeeTraining.objects.create(company=other,employee=outsider,course_name="Curso externo",start_date=date(2026,11,10),created_by=self.user)
  response=self.client.get(f"{self.url}{foreign_training.id}/documents/")
  self.assertEqual(response.status_code,404)


class EmployeeTrainingRequirementApiTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Matriz",document="66554433000190")
  self.other=Company.objects.create(name="Outra Empresa Matriz",document="66554433000191")
  self.department=Department.objects.create(company=self.company,name="Operacional")
  self.user=User.objects.create_user(username="rh-matriz",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="MX-001",full_name="Colaborador Matriz",department=self.department,job_title="Técnico")
  self.client=APIClient();self.client.force_authenticate(self.user)
  self.base=f"/api/companies/{self.company.id}/"
  self.requirements_url=self.base+"training-requirements/"
 def payload(self,**extra):
  data={"course_name":"Segurança no Trabalho","department":self.department.id,"job_title":"Técnico","workload_hours":"8","validity_months":12,"due_soon_days":30,"is_active":True}
  data.update(extra);return data
 def test_create_requirement_and_audit(self):
  response=self.client.post(self.requirements_url,self.payload(),format="json")
  self.assertEqual(response.status_code,201,response.data)
  self.assertEqual(response.data["department_name"],"Operacional")
  self.assertTrue(AuditEvent.objects.filter(company=self.company,action="training_requirement.created").exists())
 def test_requirement_rejects_foreign_department(self):
  foreign=Department.objects.create(company=self.other,name="Externo")
  response=self.client.post(self.requirements_url,self.payload(department=foreign.id),format="json")
  self.assertEqual(response.status_code,400)
 def test_matrix_marks_pending_and_completed_training(self):
  self.client.post(self.requirements_url,self.payload(),format="json")
  url=self.base+"training-compliance/"
  pending=self.client.get(url)
  self.assertEqual(pending.status_code,200,pending.data)
  self.assertEqual(pending.data["summary"]["pending"],1)
  EmployeeTraining.objects.create(company=self.company,employee=self.employee,course_name="Segurança no Trabalho",start_date=date(2026,1,10),end_date=date(2026,1,10),status="completed",created_by=self.user)
  completed=self.client.get(url)
  self.assertEqual(completed.data["summary"]["compliant"],1)
  self.assertEqual(completed.data["results"][0]["status"],"compliant")
 def test_matrix_applies_department_and_job_title_scope(self):
  self.client.post(self.requirements_url,self.payload(),format="json")
  other=Employee.objects.create(company=self.company,employee_number="MX-002",full_name="Outro Cargo",job_title="Analista")
  response=self.client.get(self.base+"training-compliance/")
  self.assertEqual(response.data["summary"]["items"],1)
 def test_matrix_is_tenant_scoped_and_role_restricted(self):
  self.client.post(self.requirements_url,self.payload(),format="json")
  outsider=User.objects.create_user(username="rh-matriz-outra")
  CompanyMembership.objects.create(company=self.other,user=outsider,role="hr")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.client.get(self.base+"training-compliance/").status_code,404)
  manager=User.objects.create_user(username="gestor-matriz")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.get(self.base+"training-compliance/").status_code,403)


@override_settings(DEBUG=True)
class SharedTimeClockTerminalTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Terminal",document="55666777000191")
  self.user=User.objects.create_user(username="admin-terminal",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="MAT-100",full_name="Pessoa Terminal")
  self.client=APIClient()
  self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/time-clock/"
 def photo(self):
  buffer=BytesIO()
  Image.new("RGB",(2,2),"white").save(buffer,format="JPEG")
  return SimpleUploadedFile("selfie.jpg",buffer.getvalue(),content_type="image/jpeg")
 def test_terminal_records_server_time_and_photo_by_employee_number(self):
  response=self.client.post(self.url,{"employee_number":"mat-100","event_type":"clock_in","photo":self.photo()},format="multipart")
  self.assertEqual(response.status_code,201,str(response.data))
  entry=TimeEntry.objects.get(pk=response.data["id"])
  self.assertEqual(entry.employee_id,self.employee.id)
  self.assertIsNotNone(entry.photo)
  self.assertLess(abs((timezone.now()-entry.occurred_at).total_seconds()),10)
  self.assertTrue(response.data["photo_attached"])
 def test_photo_can_only_be_viewed_through_authenticated_company_endpoint(self):
  response=self.client.post(self.url,{"employee_number":"MAT-100","event_type":"clock_in","photo":self.photo()},format="multipart")
  self.assertEqual(response.status_code,201)
  photo_response=self.client.get(f"/api/companies/{self.company.id}/time-entries/{response.data['id']}/photo/")
  self.assertEqual(photo_response.status_code,200)
  self.assertEqual(photo_response["Content-Type"],"image/jpeg")
  self.assertIn("no-store",photo_response["Cache-Control"])
 def test_terminal_identifies_employee_and_returns_valid_next_events(self):
  response=self.client.get(self.url,{"employee_number":"MAT-100"})
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.data["employee_name"],"Pessoa Terminal")
  self.assertEqual(response.data["allowed_events"],[{"value":"clock_in","label":"Entrada"}])
 @override_settings(DEBUG=False,DOCUMENT_STORAGE_BACKEND="local")
 def test_production_terminal_refuses_temporary_local_photo_storage(self):
  response=self.client.post(self.url,{"employee_number":"MAT-100","event_type":"clock_in","photo":self.photo()},format="multipart")
  self.assertEqual(response.status_code,503)
  self.assertIn("armazenamento temporário",str(response.data).lower())
  self.assertEqual(TimeEntry.objects.count(),0)
 def test_terminal_requires_photo(self):
  response=self.client.post(self.url,{"employee_number":"MAT-100","event_type":"clock_in"},format="multipart")
  self.assertEqual(response.status_code,400)
  self.assertIn("photo",response.data)
 def test_terminal_does_not_find_employee_from_another_company(self):
  other=Company.objects.create(name="Outra Empresa Terminal",document="55666777000192")
  Employee.objects.create(company=other,employee_number="OUT-1",full_name="Pessoa Externa")
  response=self.client.post(self.url,{"employee_number":"OUT-1","event_type":"clock_in","photo":self.photo()},format="multipart")
  self.assertEqual(response.status_code,400)
  self.assertEqual(TimeEntry.objects.count(),0)
 def test_terminal_requires_company_hr_membership(self):
  employee_user=User.objects.create_user(username="colaborador-terminal",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=employee_user,role="employee")
  self.client.force_authenticate(employee_user)
  response=self.client.post(self.url,{"employee_number":"MAT-100","event_type":"clock_in","photo":self.photo()},format="multipart")
  self.assertEqual(response.status_code,403)
  self.assertEqual(TimeEntry.objects.count(),0)


class BrazilianDocumentValidatorTests(SimpleTestCase):
 def test_cpf_validation(self):
  self.assertTrue(validators.is_valid_cpf("529.982.247-25"))
  self.assertTrue(validators.is_valid_cpf("11144477735"))
  self.assertFalse(validators.is_valid_cpf("529.982.247-24"))
  self.assertFalse(validators.is_valid_cpf("111.111.111-11"))
  self.assertFalse(validators.is_valid_cpf("123"))
 def test_cnpj_validation(self):
  self.assertTrue(validators.is_valid_cnpj("12.345.678/0001-95"))
  self.assertTrue(validators.is_valid_cnpj("11.222.333/0001-81"))
  self.assertFalse(validators.is_valid_cnpj("12.345.678/0001-96"))
  self.assertFalse(validators.is_valid_cnpj("00.000.000/0000-00"))
 def test_cpf_mask_and_format(self):
  self.assertEqual(validators.mask_cpf("529.982.247-25"),"***.982.247-**")
  self.assertEqual(validators.format_cpf("52998224725"),"529.982.247-25")
  self.assertEqual(validators.mask_cpf(""),"")
 def test_csv_safe_neutralizes_formulas(self):
  for dangerous in ["=1+1","+SUM(A1)","-2+3","@cmd","\tvalor"]:
   self.assertTrue(validators.csv_safe(dangerous).startswith("'"),dangerous)
  self.assertEqual(validators.csv_safe("Maria"),"Maria")
  self.assertEqual(validators.csv_safe(None),"")


class ModelRepresentationTests(TestCase):
 def test_time_bank_adjustment_str_does_not_raise(self):
  company=Company.objects.create(name="Empresa Str",document="10101010000101")
  user=User.objects.create_user(username="rh-str",password="SenhaForte!2026")
  employee=Employee.objects.create(company=company,employee_number="STR-1",full_name="Pessoa Str")
  item=TimeBankAdjustment.objects.create(company=company,employee=employee,adjustment_date=date(2026,11,1),minutes=30,reason="Teste",created_by=user)
  self.assertIn("30 min",str(item))


class CompanyDocumentValidationTests(TestCase):
 def test_registration_rejects_cnpj_with_invalid_check_digits(self):
  admin=User.objects.create_superuser(username="plat-admin-doc",email="plat-doc@example.com",password="SenhaForte!2026")
  client=APIClient(); client.force_authenticate(admin)
  payload={"company_name":"Empresa CNPJ Inválido","document":"12.345.678/0001-96","owner_name":"Responsável","email":"cnpj-invalido@example.com","password":"UmaSenhaMuitoForte!2026","password_confirm":"UmaSenhaMuitoForte!2026"}
  response=client.post("/api/auth/register-company/",payload,format="json")
  self.assertEqual(response.status_code,400)
  self.assertIn("document",response.data)
  self.assertFalse(Company.objects.filter(name="Empresa CNPJ Inválido").exists())


class EmployeeCpfTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa CPF",document="20202020000102")
  self.hr=User.objects.create_user(username="rh-cpf",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.hr,role="hr")
  self.client=APIClient(); self.client.force_authenticate(self.hr)
  self.url=f"/api/companies/{self.company.id}/employees/"
 def payload(self,number,**extra):
  data={"employee_number":str(number),"full_name":f"Colaborador {number}","birth_date":"1990-01-01","hire_date":"2026-01-01","weekly_hours":"40.00"}
  data.update(extra); return data
 def test_hr_registers_cpf_normalized_and_sees_full_value(self):
  response=self.client.post(self.url,self.payload(1,cpf="529.982.247-25"),format="json")
  self.assertEqual(response.status_code,201,response.data)
  self.assertEqual(response.data["cpf"],"52998224725")
  self.assertEqual(Employee.objects.get(pk=response.data["id"]).cpf,"52998224725")
 def test_invalid_cpf_is_rejected(self):
  response=self.client.post(self.url,self.payload(2,cpf="529.982.247-24"),format="json")
  self.assertEqual(response.status_code,400)
  self.assertIn("cpf",response.data)
 def test_duplicate_cpf_is_blocked_inside_company_but_allowed_in_another(self):
  self.assertEqual(self.client.post(self.url,self.payload(3,cpf="52998224725"),format="json").status_code,201)
  duplicate=self.client.post(self.url,self.payload(4,cpf="529.982.247-25"),format="json")
  self.assertEqual(duplicate.status_code,400)
  self.assertIn("cpf",duplicate.data)
  other=Company.objects.create(name="Outra Empresa CPF",document="20202020000103")
  other_hr=User.objects.create_user(username="rh-cpf-outro",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=other,user=other_hr,role="hr")
  other_client=APIClient(); other_client.force_authenticate(other_hr)
  allowed=other_client.post(f"/api/companies/{other.id}/employees/",self.payload(3,cpf="52998224725"),format="json")
  self.assertEqual(allowed.status_code,201,allowed.data)
 def test_employees_without_cpf_are_still_accepted(self):
  response=self.client.post(self.url,self.payload(5),format="json")
  self.assertEqual(response.status_code,201,response.data)
  self.assertEqual(response.data["cpf"],"")
 def test_manager_receives_masked_cpf(self):
  Employee.objects.create(company=self.company,employee_number="M-1",full_name="Pessoa Mascarada",cpf="52998224725")
  manager=User.objects.create_user(username="gestor-cpf",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  response=self.client.get(self.url)
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.data[0]["cpf"],"***.982.247-**")
 def test_hr_can_update_cpf_on_detail(self):
  employee=Employee.objects.create(company=self.company,employee_number="U-1",full_name="Pessoa Atualiza")
  response=self.client.patch(f"{self.url}{employee.id}/",{"cpf":"111.444.777-35"},format="json")
  self.assertEqual(response.status_code,200,response.data)
  self.assertEqual(response.data["cpf"],"11144477735")
 def test_admission_cpf_is_validated_and_carried_to_employee(self):
  admissions=f"/api/companies/{self.company.id}/admissions/"
  base={"full_name":"Admitida","employee_number":"ADM-CPF-1","job_title":"Analista","planned_hire_date":"2026-11-10","weekly_hours":"40.00","required_documents":[]}
  invalid=self.client.post(admissions,dict(base,cpf="111.111.111-11"),format="json")
  self.assertEqual(invalid.status_code,400)
  self.assertIn("cpf",invalid.data)
  created=self.client.post(admissions,dict(base,cpf="529.982.247-25"),format="json")
  self.assertEqual(created.status_code,201,created.data)
  done=self.client.post(f"{admissions}{created.data['id']}/finalize/",{},format="json")
  self.assertEqual(done.status_code,201,done.data)
  self.assertEqual(Employee.objects.get(pk=done.data["employee_id"]).cpf,"52998224725")


class EmployeeFilterAndExportTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Exporta",document="30303030000103")
  self.hr=User.objects.create_user(username="rh-export",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.hr,role="hr")
  self.department=Department.objects.create(company=self.company,name="Financeiro")
  self.ana=Employee.objects.create(company=self.company,employee_number="E-1",full_name="Ana Souza",job_title="Analista",department=self.department,cpf="52998224725",hire_date=date(2025,3,10))
  self.bruno=Employee.objects.create(company=self.company,employee_number="E-2",full_name="Bruno Lima",job_title="Auxiliar",is_active=False)
  self.client=APIClient(); self.client.force_authenticate(self.hr)
  self.url=f"/api/companies/{self.company.id}/employees/"
 def test_search_and_active_filters(self):
  self.assertEqual([item["full_name"] for item in self.client.get(self.url,{"search":"ana"}).data],["Ana Souza"])
  self.assertEqual([item["full_name"] for item in self.client.get(self.url,{"active":"false"}).data],["Bruno Lima"])
  self.assertEqual(len(self.client.get(self.url,{"active":"true"}).data),1)
  self.assertEqual([item["full_name"] for item in self.client.get(self.url,{"department":self.department.id}).data],["Ana Souza"])
 def test_invalid_filter_values_return_400(self):
  self.assertEqual(self.client.get(self.url,{"active":"talvez"}).status_code,400)
  self.assertEqual(self.client.get(self.url,{"department":"abc"}).status_code,400)
 def test_csv_export_content_headers_and_audit(self):
  response=self.client.get(f"{self.url}export/")
  self.assertEqual(response.status_code,200)
  self.assertTrue(response["Content-Type"].startswith("text/csv"))
  self.assertIn("attachment",response["Content-Disposition"])
  text=response.content.decode("utf-8")
  self.assertTrue(text.startswith("\ufeff"))
  self.assertIn("Matrícula;Nome;CPF",text)
  self.assertIn("Ana Souza",text)
  self.assertIn("529.982.247-25",text)
  self.assertIn("10/03/2025",text)
  self.assertTrue(AuditEvent.objects.filter(company=self.company,action="employee.exported").exists())
 def test_csv_export_respects_filters(self):
  text=self.client.get(f"{self.url}export/",{"active":"false"}).content.decode("utf-8")
  self.assertIn("Bruno Lima",text)
  self.assertNotIn("Ana Souza",text)
 def test_csv_export_neutralizes_spreadsheet_formulas(self):
  Employee.objects.create(company=self.company,employee_number="E-3",full_name="=HYPERLINK(\"http://x\")",job_title="@SUM(A1)")
  text=self.client.get(f"{self.url}export/").content.decode("utf-8")
  self.assertIn("'=HYPERLINK",text)
  self.assertIn("'@SUM(A1)",text)
  self.assertNotIn(";=HYPERLINK",text)
 def test_csv_export_is_restricted_and_company_scoped(self):
  manager=User.objects.create_user(username="gestor-export",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.get(f"{self.url}export/").status_code,403)
  other=Company.objects.create(name="Outra Empresa Export",document="30303030000104")
  outsider=User.objects.create_user(username="rh-export-outro",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=other,user=outsider,role="hr")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.client.get(f"{self.url}export/").status_code,404)


class DepartmentAndUnitCrudTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Catálogo",document="40404040000104")
  self.hr=User.objects.create_user(username="rh-catalogo",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.hr,role="hr")
  self.client=APIClient(); self.client.force_authenticate(self.hr)
  self.departments=f"/api/companies/{self.company.id}/departments/"
  self.units=f"/api/companies/{self.company.id}/units/"
 def test_duplicate_names_return_400_instead_of_server_error(self):
  self.assertEqual(self.client.post(self.departments,{"name":"Financeiro"},format="json").status_code,201)
  duplicate=self.client.post(self.departments,{"name":"financeiro"},format="json")
  self.assertEqual(duplicate.status_code,400)
  self.assertIn("name",duplicate.data)
  self.assertEqual(self.client.post(self.units,{"name":"Matriz"},format="json").status_code,201)
  self.assertEqual(self.client.post(self.units,{"name":"MATRIZ"},format="json").status_code,400)
 def test_department_can_be_renamed_and_audited(self):
  created=self.client.post(self.departments,{"name":"Compras"},format="json")
  response=self.client.patch(f"{self.departments}{created.data['id']}/",{"name":"Suprimentos"},format="json")
  self.assertEqual(response.status_code,200,response.data)
  self.assertEqual(response.data["name"],"Suprimentos")
  self.assertTrue(AuditEvent.objects.filter(company=self.company,action="department.updated").exists())
 def test_rename_to_same_name_is_not_flagged_as_duplicate(self):
  created=self.client.post(self.departments,{"name":"Jurídico"},format="json")
  response=self.client.patch(f"{self.departments}{created.data['id']}/",{"name":"Jurídico","is_active":True},format="json")
  self.assertEqual(response.status_code,200,response.data)
 def test_department_with_active_employees_cannot_be_inactivated(self):
  department=Department.objects.create(company=self.company,name="Operações")
  employee=Employee.objects.create(company=self.company,employee_number="C-1",full_name="Pessoa Ops",department=department)
  listed=self.client.get(self.departments)
  self.assertEqual(listed.data[0]["employee_count"],1)
  blocked=self.client.patch(f"{self.departments}{department.id}/",{"is_active":False},format="json")
  self.assertEqual(blocked.status_code,400)
  self.assertIn("is_active",blocked.data)
  employee.is_active=False; employee.save(update_fields=["is_active"])
  allowed=self.client.patch(f"{self.departments}{department.id}/",{"is_active":False},format="json")
  self.assertEqual(allowed.status_code,200,allowed.data)
  department.refresh_from_db()
  self.assertFalse(department.is_active)
 def test_unit_with_active_employees_cannot_be_inactivated(self):
  unit=CompanyUnit.objects.create(company=self.company,name="Filial Norte")
  Employee.objects.create(company=self.company,employee_number="C-2",full_name="Pessoa Filial",unit=unit)
  blocked=self.client.patch(f"{self.units}{unit.id}/",{"is_active":False},format="json")
  self.assertEqual(blocked.status_code,400)
 def test_catalog_detail_is_role_and_company_scoped(self):
  department=Department.objects.create(company=self.company,name="Marketing")
  manager=User.objects.create_user(username="gestor-catalogo",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.patch(f"{self.departments}{department.id}/",{"name":"Outro"},format="json").status_code,403)
  other=Company.objects.create(name="Outra Empresa Catálogo",document="40404040000105")
  outsider=User.objects.create_user(username="rh-catalogo-outro",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=other,user=outsider,role="hr")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.client.patch(f"{self.departments}{department.id}/",{"name":"Invasão"},format="json").status_code,404)
  department.refresh_from_db()
  self.assertEqual(department.name,"Marketing")


class PlainEmployeeRoleAccessTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Perfis",document="50505050000105")
  self.hr=User.objects.create_user(username="rh-perfis",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.hr,role="hr")
  self.worker=User.objects.create_user(username="colaborador-perfis",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.worker,role="employee")
  Employee.objects.create(company=self.company,employee_number="P-1",full_name="Colega Sensível")
 def test_plain_employee_cannot_read_company_data(self):
  client=APIClient(); client.force_authenticate(self.worker)
  base=f"/api/companies/{self.company.id}"
  for path in ["/employees/","/leaves/","/vacation-periods/","/time-entries/","/departments/","/units/","/work-schedules/","/attendance/monthly-summary/","/documents/","/notifications/"]:
   self.assertEqual(client.get(base+path).status_code,403,path)
 def test_plain_employee_can_still_list_own_memberships(self):
  client=APIClient(); client.force_authenticate(self.worker)
  response=client.get("/api/me/companies/")
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.data),1)
 def test_hr_access_is_unchanged(self):
  client=APIClient(); client.force_authenticate(self.hr)
  self.assertEqual(client.get(f"/api/companies/{self.company.id}/employees/").status_code,200)
 def test_user_without_membership_sees_no_data(self):
  stranger=User.objects.create_user(username="estranho-perfis",password="SenhaForte!2026")
  client=APIClient(); client.force_authenticate(stranger)
  listed=client.get(f"/api/companies/{self.company.id}/employees/")
  self.assertEqual(listed.status_code,200)
  self.assertEqual(len(listed.data),0)
  self.assertEqual(client.get(f"/api/companies/{self.company.id}/employees/export/").status_code,404)


class LoginThrottleTests(TestCase):
 def setUp(self):
  cache.clear()
  User.objects.create_user(username="login-teste@example.com",email="login-teste@example.com",password="SenhaForte!2026")
 def tearDown(self):
  cache.clear()
 def test_repeated_failed_logins_are_throttled(self):
  limit=int(settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["login"].split("/")[0])
  client=APIClient()
  for _ in range(limit):
   response=client.post("/api/auth/token/",{"username":"login-teste@example.com","password":"errada"},format="json")
   self.assertEqual(response.status_code,401)
  blocked=client.post("/api/auth/token/",{"username":"login-teste@example.com","password":"SenhaForte!2026"},format="json")
  self.assertEqual(blocked.status_code,429)


class DocumentSignatureTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Assinatura",document="60606060000106")
  self.user=User.objects.create_user(username="rh-assinatura",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.user,role="hr")
  self.employee=Employee.objects.create(company=self.company,employee_number="S-1",full_name="Pessoa Assinatura")
  self.client=APIClient(); self.client.force_authenticate(self.user)
  self.url=f"/api/companies/{self.company.id}/documents/"
 def upload(self,content,name="documento.pdf",content_type="application/pdf"):
  return self.client.post(self.url,{"employee":self.employee.id,"title":"Documento","file":SimpleUploadedFile(name,content,content_type=content_type)},format="multipart")
 def test_file_with_mismatched_content_is_rejected(self):
  response=self.upload(b"<html><script>alert(1)</script></html>")
  self.assertEqual(response.status_code,400)
  self.assertIn("file",response.data)
  self.assertEqual(EmployeeDocument.objects.filter(company=self.company).count(),0)
 def test_valid_pdf_jpeg_and_png_signatures_are_accepted(self):
  self.assertEqual(self.upload(b"%PDF-1.7 conteudo").status_code,201)
  self.assertEqual(self.upload(b"\xff\xd8\xff\xe0 jpeg",name="foto.jpg",content_type="image/jpeg").status_code,201)
  self.assertEqual(self.upload(b"\x89PNG\r\n\x1a\n png",name="imagem.png",content_type="image/png").status_code,201)
 def test_png_declared_as_pdf_is_rejected(self):
  self.assertEqual(self.upload(b"\x89PNG\r\n\x1a\n png").status_code,400)



class EmployeeCsvImportTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Importa",document="70707070000107",active_employee_limit=5)
  self.hr=User.objects.create_user(username="rh-importa",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.hr,role="hr")
  Department.objects.create(company=self.company,name="Financeiro")
  self.client=APIClient(); self.client.force_authenticate(self.hr)
  self.url=f"/api/companies/{self.company.id}/employees/import/"
 def send(self,text,confirm=False,encoding="utf-8-sig"):
  payload={"file":SimpleUploadedFile("colaboradores.csv",text.encode(encoding),content_type="text/csv")}
  if confirm: payload["confirm"]="true"
  return self.client.post(self.url,payload,format="multipart")
 HEADER="Matrícula;Nome;CPF;Cargo;Departamento;Admissão;Jornada semanal (h)\n"
 def test_preview_validates_without_saving(self):
  response=self.send(self.HEADER+"1;Ana Souza;529.982.247-25;Analista;Financeiro;10/03/2025;44,00\n2;Bruno Lima;;Auxiliar;;01/02/2025;40\n")
  self.assertEqual(response.status_code,200,response.data)
  self.assertEqual((response.data["total"],response.data["valid"],response.data["invalid"]),(2,2,0))
  self.assertFalse(response.data["confirmed"])
  self.assertEqual(Employee.objects.filter(company=self.company).count(),0)
 def test_confirm_creates_employees_schedule_and_audit(self):
  response=self.send(self.HEADER+"1;Ana Souza;529.982.247-25;Analista;Financeiro;10/03/2025;44,00\n",confirm=True)
  self.assertEqual(response.status_code,201,response.data)
  employee=Employee.objects.get(company=self.company,employee_number="1")
  self.assertEqual(employee.cpf,"52998224725")
  self.assertEqual(employee.department.name,"Financeiro")
  self.assertEqual(str(employee.weekly_hours),"44.00")
  self.assertTrue(AuditEvent.objects.filter(company=self.company,action="employee.imported").exists())
 def test_rows_with_errors_block_confirmation_and_nothing_is_saved(self):
  text=self.HEADER+"1;Ana;529.982.247-25;;Financeiro;10/03/2025;40\n2;Bruno;111.111.111-11;;Inexistente;10/03/2025;40\n3;Carla;;;;31/02/2025;40\n"
  preview=self.send(text)
  self.assertEqual(preview.data["invalid"],2)
  lines={item["line"]:item["errors"] for item in preview.data["errors"]}
  self.assertIn("cpf",lines[3]); self.assertIn("department",lines[3]); self.assertIn("hire_date",lines[4])
  blocked=self.send(text,confirm=True)
  self.assertEqual(blocked.status_code,400)
  self.assertEqual(Employee.objects.filter(company=self.company).count(),0)
 def test_duplicates_in_file_and_in_database_are_reported(self):
  Employee.objects.create(company=self.company,employee_number="9",full_name="Já Existe",cpf="11144477735")
  text=self.HEADER+"1;Ana;529.982.247-25;;;;40\n1;Ana Repetida;;;;;40\n9;Outro;;;;;40\n5;Cpf Banco;111.444.777-35;;;;40\n6;Cpf Arquivo;529.982.247-25;;;;40\n"
  errors={item["line"]:item["errors"] for item in self.send(text).data["errors"]}
  self.assertIn("employee_number",errors[3]); self.assertIn("employee_number",errors[4])
  self.assertIn("cpf",errors[5]); self.assertIn("cpf",errors[6])
  self.assertNotIn(2,errors)
 def test_plan_limit_blocks_import(self):
  for number in range(4): Employee.objects.create(company=self.company,employee_number=f"L-{number}",full_name=f"Ativo {number}")
  text=self.HEADER+"1;Ana;;;;;40\n2;Bruno;;;;;40\n"
  preview=self.send(text)
  self.assertIn("plano",preview.data["limit_error"])
  self.assertEqual(self.send(text,confirm=True).status_code,400)
  self.assertEqual(Employee.objects.filter(company=self.company).count(),4)
 def test_file_level_errors(self):
  self.assertEqual(self.send("Nome;Cargo\nAna;x\n").status_code,400)
  self.assertEqual(self.client.post(self.url,{},format="multipart").status_code,400)
 def test_latin1_and_comma_delimited_files_are_accepted(self):
  response=self.send("matricula,nome\n1,José da Conceição\n",confirm=True,encoding="latin-1")
  self.assertEqual(response.status_code,201,response.data)
  self.assertEqual(Employee.objects.get(company=self.company,employee_number="1").full_name,"José da Conceição")
 def test_import_is_restricted_by_role_and_company(self):
  manager=User.objects.create_user(username="gestor-importa",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.send(self.HEADER+"1;Ana;;;;;40\n").status_code,403)
  outsider=User.objects.create_user(username="rh-importa-outro",password="SenhaForte!2026")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.send(self.HEADER+"1;Ana;;;;;40\n").status_code,404)


class EmployeeNumberUniquenessTests(TestCase):
 def test_duplicate_employee_number_returns_400_not_500(self):
  company=Company.objects.create(name="Empresa Matrícula",document="80808080000108")
  hr=User.objects.create_user(username="rh-matricula",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=company,user=hr,role="hr")
  client=APIClient(); client.force_authenticate(hr)
  url=f"/api/companies/{company.id}/employees/"
  payload={"employee_number":"77","full_name":"Primeiro","weekly_hours":"40.00"}
  self.assertEqual(client.post(url,payload,format="json").status_code,201)
  duplicate=client.post(url,dict(payload,full_name="Segundo"),format="json")
  self.assertEqual(duplicate.status_code,400)
  self.assertIn("employee_number",duplicate.data)
  first=Employee.objects.get(company=company,employee_number="77")
  same=client.patch(f"{url}{first.id}/",{"employee_number":"77","job_title":"Chefe"},format="json")
  self.assertEqual(same.status_code,200,same.data)


class IndicatorCalculationTests(SimpleTestCase):
 def test_turnover_rate(self):
  self.assertEqual(indicators.turnover_rate(100,10,10),10.0)
  self.assertEqual(indicators.turnover_rate(90,0,10),10.5)
  self.assertIsNone(indicators.turnover_rate(0,0,0))
 def test_tenure_months(self):
  self.assertEqual(indicators.tenure_months(date(2025,3,10),date(2026,12,1)),20)
  self.assertEqual(indicators.tenure_months(date(2026,12,15),date(2026,12,1)),0)


class HrIndicatorsAndTemplateTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Indicadores",document="90909090000109",active_employee_limit=50)
  self.hr=User.objects.create_user(username="rh-indicadores",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.hr,role="hr")
  self.client=APIClient(); self.client.force_authenticate(self.hr)
  self.today=timezone.localdate()
  fin=Department.objects.create(company=self.company,name="Financeiro")
  ops=Department.objects.create(company=self.company,name="Operações")
  recent=self.today-timedelta(days=60); old=self.today-timedelta(days=800)
  Employee.objects.create(company=self.company,employee_number="1",full_name="A",department=fin,hire_date=recent)
  Employee.objects.create(company=self.company,employee_number="2",full_name="B",department=fin,hire_date=old)
  Employee.objects.create(company=self.company,employee_number="3",full_name="C",department=ops,hire_date=old)
  Employee.objects.create(company=self.company,employee_number="4",full_name="D",hire_date=old)
  gone=Employee.objects.create(company=self.company,employee_number="5",full_name="E",department=ops,hire_date=old,is_active=False)
  EmployeeSeparation.objects.create(company=self.company,employee=gone,responsible=self.hr,status=EmployeeSeparation.Status.COMPLETED,termination_date=self.today-timedelta(days=30),checklist=[])
  old_gone=Employee.objects.create(company=self.company,employee_number="6",full_name="F",hire_date=old,is_active=False)
  EmployeeSeparation.objects.create(company=self.company,employee=old_gone,responsible=self.hr,status=EmployeeSeparation.Status.COMPLETED,termination_date=self.today-timedelta(days=700),checklist=[])
 def test_indicators_values(self):
  response=self.client.get(f"/api/companies/{self.company.id}/indicators/")
  self.assertEqual(response.status_code,200,response.data)
  data=response.data
  self.assertEqual((data["active_total"],data["inactive_total"]),(4,2))
  self.assertEqual((data["hires_12m"],data["separations_12m"]),(1,1))
  # início estimado = 4 - 1 + 1 = 4; média 4; turnover = 1/4 = 25%
  self.assertEqual(data["turnover_12m_percent"],25.0)
  self.assertEqual({row["name"]:row["total"] for row in data["by_department"]},{"Financeiro":2,"Operações":1,"Sem departamento":1})
  self.assertIsNotNone(data["average_tenure_months"])
 def test_indicators_are_restricted_and_scoped(self):
  manager=User.objects.create_user(username="gestor-indicadores",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=manager,role="manager")
  self.client.force_authenticate(manager)
  self.assertEqual(self.client.get(f"/api/companies/{self.company.id}/indicators/").status_code,403)
  outsider=User.objects.create_user(username="rh-indicadores-outro",password="SenhaForte!2026")
  self.client.force_authenticate(outsider)
  self.assertEqual(self.client.get(f"/api/companies/{self.company.id}/indicators/").status_code,404)
 def test_import_template_is_importable(self):
  response=self.client.get(f"/api/companies/{self.company.id}/employees/import/template/")
  self.assertEqual(response.status_code,200)
  self.assertIn("attachment",response["Content-Disposition"])
  rows,error=importers.read_employee_rows(response.content)
  self.assertIsNone(error)
  self.assertEqual(rows[0]["data"]["full_name"],"Maria da Silva")
  self.assertEqual(rows[0]["errors"],{})


class EmployeeImportCreateMissingTests(TestCase):
 def setUp(self):
  self.company=Company.objects.create(name="Empresa Cria Catálogo",document="12121212000112",active_employee_limit=10)
  self.hr=User.objects.create_user(username="rh-cria-catalogo",password="SenhaForte!2026")
  CompanyMembership.objects.create(company=self.company,user=self.hr,role="hr")
  self.client=APIClient(); self.client.force_authenticate(self.hr)
  self.url=f"/api/companies/{self.company.id}/employees/import/"
 def send(self,text,**flags):
  payload={"file":SimpleUploadedFile("c.csv",text.encode("utf-8"),content_type="text/csv")}
  payload.update({key:"true" for key,value in flags.items() if value})
  return self.client.post(self.url,payload,format="multipart")
 TEXT="Matrícula;Nome;Departamento;Unidade\n1;Ana;Jurídico;Matriz\n2;Bruno;jurídico;\n"
 def test_missing_catalog_is_an_error_by_default(self):
  response=self.send(self.TEXT)
  self.assertEqual(response.data["invalid"],2)
  self.assertEqual(Department.objects.filter(company=self.company).count(),0)
 def test_preview_lists_what_would_be_created_without_saving(self):
  response=self.send(self.TEXT,create_missing=True)
  self.assertEqual(response.data["invalid"],0)
  self.assertEqual(response.data["to_create"],{"departments":["Jurídico"],"units":["Matriz"]})
  self.assertEqual(Department.objects.filter(company=self.company).count(),0)
 def test_confirm_creates_catalog_once_and_links_employees(self):
  response=self.send(self.TEXT,create_missing=True,confirm=True)
  self.assertEqual(response.status_code,201,response.data)
  self.assertEqual(Department.objects.filter(company=self.company).count(),1)
  self.assertEqual(CompanyUnit.objects.filter(company=self.company).count(),1)
  ana=Employee.objects.get(company=self.company,employee_number="1")
  bruno=Employee.objects.get(company=self.company,employee_number="2")
  self.assertEqual(ana.department_id,bruno.department_id)
  self.assertEqual(ana.unit.name,"Matriz")
  self.assertIsNone(bruno.unit)
 def test_inactive_catalog_name_is_reported_instead_of_server_error(self):
  Department.objects.create(company=self.company,name="Jurídico",is_active=False)
  response=self.send(self.TEXT,create_missing=True,confirm=True)
  self.assertEqual(response.status_code,400)
  self.assertIn("inativo",response.data["errors"][0]["errors"]["department"])
  self.assertEqual(Employee.objects.filter(company=self.company).count(),0)
