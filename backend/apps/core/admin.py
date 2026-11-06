from django.contrib import admin
from .models import Company,CompanyMembership,CompanyUnit,Department
admin.site.register(Company)
admin.site.register(CompanyMembership)
admin.site.register(CompanyUnit)
admin.site.register(Department)
