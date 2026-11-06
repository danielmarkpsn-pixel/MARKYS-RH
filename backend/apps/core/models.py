from django.conf import settings
from django.db import models
class Company(models.Model):
 class Status(models.TextChoices):
  ACTIVE="active","Ativa"
  SUSPENDED="suspended","Suspensa"
  CANCELLED="cancelled","Cancelada"
 name=models.CharField(max_length=180)
 trade_name=models.CharField(max_length=180,blank=True)
 document=models.CharField(max_length=18,unique=True)
 email=models.EmailField(blank=True)
 phone=models.CharField(max_length=30,blank=True)
 status=models.CharField(max_length=20,choices=Status.choices,default=Status.ACTIVE)
 plan_code=models.CharField(max_length=30,default="starter")
 active_employee_limit=models.PositiveIntegerField(default=100)
 created_at=models.DateTimeField(auto_now_add=True)
 def __str__(self): return self.trade_name or self.name
class CompanyMembership(models.Model):
 class Role(models.TextChoices):
  OWNER="owner","Proprietário"
  ADMIN="admin","Administrador"
  HR="hr","Recursos Humanos"
  MANAGER="manager","Gestor"
  EMPLOYEE="employee","Colaborador"
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="memberships")
 user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="company_memberships")
 role=models.CharField(max_length=20,choices=Role.choices,default=Role.EMPLOYEE)
 is_active=models.BooleanField(default=True)
 class Meta:
  constraints=[models.UniqueConstraint(fields=["company","user"],name="uniq_company_user_membership")]
class CompanyUnit(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="units")
 name=models.CharField(max_length=150)
 code=models.CharField(max_length=30,blank=True)
 is_active=models.BooleanField(default=True)
 class Meta:
  constraints=[models.UniqueConstraint(fields=["company","name"],name="uniq_unit_name_per_company")]
class Department(models.Model):
 company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="departments")
 name=models.CharField(max_length=150)
 is_active=models.BooleanField(default=True)
 class Meta:
  constraints=[models.UniqueConstraint(fields=["company","name"],name="uniq_department_name_per_company")]
