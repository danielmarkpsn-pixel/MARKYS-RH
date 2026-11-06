from django.urls import path
from .views import attendance_daily_summary,MyCompaniesView,CompanyUnitListCreateView,DepartmentListCreateView,EmployeeListCreateView,EmployeeDetailView,LeaveRecordListCreateView,LeaveRecordDetailView,TimeEntryListCreateView
urlpatterns=[
 path("me/companies/",MyCompaniesView.as_view()),
 path("companies/<int:company_id>/units/",CompanyUnitListCreateView.as_view()),
 path("companies/<int:company_id>/departments/",DepartmentListCreateView.as_view()),
 path("companies/<int:company_id>/employees/",EmployeeListCreateView.as_view()),
 path("companies/<int:company_id>/employees/<int:pk>/",EmployeeDetailView.as_view()),
 path("companies/<int:company_id>/leaves/",LeaveRecordListCreateView.as_view()),
 path("companies/<int:company_id>/leaves/<int:pk>/",LeaveRecordDetailView.as_view()),
 path("companies/<int:company_id>/time-entries/",TimeEntryListCreateView.as_view()),
 path("companies/<int:company_id>/attendance/daily-summary/",attendance_daily_summary),
]
