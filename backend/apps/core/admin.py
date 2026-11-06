from django.contrib import admin
from .models import Company,CompanyMembership,CompanyUnit,Department,Employee
admin.site.register(Company)
admin.site.register(CompanyMembership)
admin.site.register(CompanyUnit)
admin.site.register(Department)

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
 list_display=("employee_number","full_name","company","job_title","is_active")
 list_filter=("company","is_active","department")
 search_fields=("employee_number","full_name","email")
