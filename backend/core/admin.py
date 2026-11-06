from django.contrib import admin
from .models import Company, CompanyUnit, Department, Membership

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'tax_id', 'plan_code', 'status', 'active_employee_limit')
    search_fields = ('name', 'legal_name', 'tax_id')
    list_filter = ('status', 'plan_code')

@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'company', 'role', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = ('user__username', 'user__email', 'company__name')

@admin.register(CompanyUnit)
class CompanyUnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'code', 'is_active')
    list_filter = ('is_active',)

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'is_active')
    list_filter = ('is_active',)
