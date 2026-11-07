from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from apps.core.models import Company
from apps.core.services.hr_notifications import refresh_company_hr_notifications

class Command(BaseCommand):
 help = "Atualiza os alertas de RH de todas as empresas ativas."
 def handle(self,*args,**options):
  companies=Company.objects.filter(status=Company.Status.ACTIVE).order_by("id")
  processed=0
  total_notifications=0
  errors=[]
  for company in companies.iterator():
   try:
    with transaction.atomic():
     total_notifications+=refresh_company_hr_notifications(company)
    processed+=1
   except Exception as exc:
    errors.append((company.id,str(exc)))
    self.stderr.write(self.style.ERROR(f"Empresa {company.id}: {exc}"))
  self.stdout.write(self.style.SUCCESS(f"Empresas processadas: {processed}. Alertas ativos: {total_notifications}."))
  if errors: raise CommandError(f"{len(errors)} empresa(s) não puderam ser atualizadas.")
