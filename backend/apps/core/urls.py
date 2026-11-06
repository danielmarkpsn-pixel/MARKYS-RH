from django.urls import path
from .views import EmployeeDocumentListCreateView,EmployeeDocumentDetailView,employee_document_download,company_hr_notifications,company_audit_events,attendance_daily_summary,attendance_monthly_summary,employee_attendance_monthly_detail,employee_attendance_monthly_review,TimeBankAdjustmentListCreateView,WorkScheduleListCreateView,EmployeeScheduleHistoryView,MyCompaniesView,CompanyUnitListCreateView,DepartmentListCreateView,EmployeeListCreateView,EmployeeDetailView,LeaveRecordListCreateView,LeaveRecordDetailView,EmployeeLeaveHistoryView,TimeEntryListCreateView,VacationPeriodListCreateView,VacationPeriodDetailView
urlpatterns=[
 path("companies/<int:company_id>/notifications/",company_hr_notifications),\n path("companies/<int:company_id>/documents/",EmployeeDocumentListCreateView.as_view()),\n path("companies/<int:company_id>/documents/<int:document_id>/download/",employee_document_download),\n path("companies/<int:company_id>/documents/<int:pk>/",EmployeeDocumentDetailView.as_view()),
 path("companies/<int:company_id>/audit/events/",company_audit_events),
 path("me/companies/",MyCompaniesView.as_view()),
 path("companies/<int:company_id>/units/",CompanyUnitListCreateView.as_view()),
 path("companies/<int:company_id>/departments/",DepartmentListCreateView.as_view()),
 path("companies/<int:company_id>/employees/",EmployeeListCreateView.as_view()),
 path("companies/<int:company_id>/employees/<int:pk>/",EmployeeDetailView.as_view()),
 path("companies/<int:company_id>/employees/<int:employee_id>/leave-history/",EmployeeLeaveHistoryView.as_view()),
 path("companies/<int:company_id>/leaves/",LeaveRecordListCreateView.as_view()),
 path("companies/<int:company_id>/leaves/<int:pk>/",LeaveRecordDetailView.as_view()),
 path("companies/<int:company_id>/vacation-periods/",VacationPeriodListCreateView.as_view()),
 path("companies/<int:company_id>/vacation-periods/<int:pk>/",VacationPeriodDetailView.as_view()),
 path("companies/<int:company_id>/time-entries/",TimeEntryListCreateView.as_view()),
 path("companies/<int:company_id>/attendance/daily-summary/",attendance_daily_summary),
 path("companies/<int:company_id>/attendance/monthly-summary/",attendance_monthly_summary),
 path("companies/<int:company_id>/employees/<int:employee_id>/attendance/monthly-detail/",employee_attendance_monthly_detail),
 path("companies/<int:company_id>/employees/<int:employee_id>/attendance/monthly-review/",employee_attendance_monthly_review),
 path("companies/<int:company_id>/time-bank-adjustments/",TimeBankAdjustmentListCreateView.as_view()),
 path("companies/<int:company_id>/work-schedules/",WorkScheduleListCreateView.as_view()),
 path("companies/<int:company_id>/employees/<int:employee_id>/schedule-history/",EmployeeScheduleHistoryView.as_view()),
]
