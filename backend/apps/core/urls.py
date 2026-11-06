from django.urls import path
from .views import MyCompaniesView,CompanyUnitListCreateView,DepartmentListCreateView,EmployeeListCreateView,EmployeeDetailView
urlpatterns=[
 path("me/companies/",MyCompaniesView.as_view()),
 path("companies/<int:company_id>/units/",CompanyUnitListCreateView.as_view()),
 path("companies/<int:company_id>/departments/",DepartmentListCreateView.as_view()),
 path("companies/<int:company_id>/employees/",EmployeeListCreateView.as_view()),\n path("companies/<int:company_id>/employees/<int:pk>/",EmployeeDetailView.as_view()),
]
