from rest_framework import serializers
from .models import CompanyMembership,CompanyUnit,Department
class MembershipSerializer(serializers.ModelSerializer):
 company_name=serializers.CharField(source="company.name",read_only=True)
 class Meta:
  model=CompanyMembership
  fields=["id","company","company_name","role","is_active"]
class CompanyUnitSerializer(serializers.ModelSerializer):
 class Meta:
  model=CompanyUnit
  fields=["id","name","code","is_active"]
  read_only_fields=["id"]
class DepartmentSerializer(serializers.ModelSerializer):
 class Meta:
  model=Department
  fields=["id","name","is_active"]
  read_only_fields=["id"]
