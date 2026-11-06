from django.urls import path
from .views import MyCompaniesView,CompanyUnitListCreateView,DepartmentListCreateView
urlpatterns=[path("me/companies/",MyCompaniesView.as_view()),path("companies/<int:company_id>/units/",CompanyUnitListCreateView.as_view()),path("companies/<int:company_id>/departments/",DepartmentListCreateView.as_view())]
