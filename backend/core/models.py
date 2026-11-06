import uuid
from django.conf import settings
from django.db import models

class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True

class Company(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Ativa'
        SUSPENDED = 'suspended', 'Suspensa'
        CANCELED = 'canceled', 'Cancelada'
    name = models.CharField(max_length=180)
    legal_name = models.CharField(max_length=220, blank=True)
    tax_id = models.CharField(max_length=18, blank=True, db_index=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    plan_code = models.CharField(max_length=30, default='starter')
    active_employee_limit = models.PositiveIntegerField(default=100)
    class Meta:
        ordering = ['name']
        verbose_name = 'empresa'
        verbose_name_plural = 'empresas'
    def __str__(self):
        return self.name

class Membership(TimeStampedModel):
    class Role(models.TextChoices):
        OWNER = 'owner', 'Proprietário'
        ADMIN = 'admin', 'Administrador'
        HR = 'hr', 'Recursos Humanos'
        MANAGER = 'manager', 'Gestor'
        EMPLOYEE = 'employee', 'Colaborador'
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='company_memberships')
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='memberships')
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.EMPLOYEE)
    is_active = models.BooleanField(default=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'company'], name='unique_user_company_membership')]
        indexes = [models.Index(fields=['company', 'is_active'], name='core_member_company_7a')]
    def __str__(self):
        return f'{self.user_id} @ {self.company_id}'

class CompanyUnit(TimeStampedModel):
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='units')
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['company', 'name'], name='unique_unit_name_per_company')]
        ordering = ['name']
    def __str__(self):
        return self.name

class Department(TimeStampedModel):
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='departments')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['company', 'name'], name='unique_department_name_per_company')]
        ordering = ['name']
    def __str__(self):
        return self.name
