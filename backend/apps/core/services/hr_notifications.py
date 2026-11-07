from datetime import date, timedelta
import calendar

from django.db import models
from django.utils import timezone

from ..models import (
    AttendanceClosure,
    AttendanceReview,
    Employee,
    EmployeeDocument,
    EmployeeTraining,
    EmployeeTrainingRequirement,
    HRNotification,
    LeaveRecord,
    TimeEntry,
    VacationPeriod,
)


def add_months_to_date(value, months):
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def sync_hr_notification(company, category, unique_key, title, message, target_date=None, employee=None):
    notification = HRNotification.objects.filter(company=company, unique_key=unique_key).first()
    if notification:
        was_inactive = not notification.is_active
        notification.category = category
        notification.title = title
        notification.message = message
        notification.target_date = target_date
        notification.employee = employee
        notification.is_active = True
        if was_inactive:
            notification.is_read = False
        notification.save(update_fields=[
            "category", "title", "message", "target_date", "employee",
            "is_active", "is_read", "updated_at",
        ])
        return notification
    return HRNotification.objects.create(
        company=company,
        category=category,
        unique_key=unique_key,
        title=title,
        message=message,
        target_date=target_date,
        employee=employee,
    )


def refresh_company_hr_notifications(company, today=None):
    """Recalcula alertas de férias, documentos, ponto e treinamentos de uma empresa."""
    today = today or timezone.localdate()
    HRNotification.objects.filter(company=company, is_active=True).update(is_active=False)

    periods = VacationPeriod.objects.filter(
        company=company,
        employee__is_active=True,
        acquisition_end__lte=today + timedelta(days=90),
    ).select_related("employee").prefetch_related("leave_records")
    for period in periods:
        used = 0
        reserved = 0
        for leave in period.leave_records.filter(kind=LeaveRecord.Kind.VACATION).exclude(status=LeaveRecord.Status.CANCELLED):
            days = (leave.end_date - leave.start_date).days + 1
            if leave.status in [LeaveRecord.Status.IN_PROGRESS, LeaveRecord.Status.COMPLETED]:
                used += days
            elif leave.status in [LeaveRecord.Status.REQUESTED, LeaveRecord.Status.APPROVED]:
                reserved += days
        available = period.entitlement_days - used - reserved
        if available <= 0:
            continue
        if (period.acquisition_end - today).days < 0:
            title = "Período aquisitivo encerrado com saldo"
            message = f"{period.employee.full_name}: período encerrado em {period.acquisition_end:%d/%m/%Y}, com {available} dia(s) ainda disponível(is)."
        else:
            title = "Período aquisitivo próximo do encerramento"
            message = f"{period.employee.full_name}: período encerra em {period.acquisition_end:%d/%m/%Y}; saldo disponível de {available} dia(s)."
        sync_hr_notification(company, "vacation_period", f"vacation-period:{period.id}", title, message, period.acquisition_end, period.employee)

    documents = EmployeeDocument.objects.filter(
        company=company,
        employee__is_active=True,
        expires_at__isnull=False,
        expires_at__lte=today + timedelta(days=60),
    ).select_related("employee")
    for document in documents:
        if (document.expires_at - today).days < 0:
            title = "Documento vencido"
            message = f'{document.employee.full_name}: o documento "{document.title}" venceu em {document.expires_at:%d/%m/%Y}.'
        else:
            title = "Documento próximo do vencimento"
            message = f'{document.employee.full_name}: o documento "{document.title}" vence em {document.expires_at:%d/%m/%Y}.'
        sync_hr_notification(company, "document_expiry", f"document-expiry:{document.id}", title, message, document.expires_at, document.employee)

    leaves = LeaveRecord.objects.filter(
        company=company,
        employee__is_active=True,
        status__in=[LeaveRecord.Status.REQUESTED, LeaveRecord.Status.APPROVED],
        start_date__gte=today,
        start_date__lte=today + timedelta(days=30),
    ).select_related("employee")
    for leave in leaves:
        sync_hr_notification(
            company, "upcoming_leave", f"leave-start:{leave.id}",
            f"{leave.get_kind_display()} programado",
            f"{leave.employee.full_name}: {leave.get_kind_display().lower()} com início em {leave.start_date:%d/%m/%Y} ({leave.get_status_display().lower()}).",
            leave.start_date, leave.employee,
        )

    if not AttendanceClosure.objects.filter(company=company, attendance_date=today).exists():
        today_entries = TimeEntry.objects.filter(
            company=company, employee__is_active=True, occurred_at__date=today,
        ).values("employee_id", "employee__full_name", "employee__employee_number").annotate(total=models.Count("id"))
        for row in today_entries:
            if row["total"] % 2:
                employee = Employee.objects.filter(pk=row["employee_id"], company=company).first()
                sync_hr_notification(
                    company, "incomplete_punch",
                    f"incomplete-punch:{row['employee_id']}:{today.isoformat()}",
                    "Marcação de ponto possivelmente incompleta",
                    f"{row['employee__full_name']} ({row['employee__employee_number']}) possui {row['total']} marcação(ões) hoje. Verifique se falta registrar uma saída ou intervalo.",
                    today, employee,
                )

    month_start = date(today.year, today.month, 1)
    previous_month_start = date(today.year - 1, 12, 1) if today.month == 1 else date(today.year, today.month - 1, 1)
    employees_with_entries = TimeEntry.objects.filter(
        company=company,
        employee__is_active=True,
        occurred_at__date__gte=previous_month_start,
        occurred_at__date__lt=month_start,
    ).values_list("employee_id", flat=True).distinct()
    reviewed_ids = set(AttendanceReview.objects.filter(
        company=company,
        month=previous_month_start,
        employee_id__in=employees_with_entries,
    ).values_list("employee_id", flat=True))
    for employee in Employee.objects.filter(
        company=company, is_active=True, id__in=employees_with_entries,
    ).exclude(id__in=reviewed_ids):
        sync_hr_notification(
            company, "pending_review",
            f"pending-review:{employee.id}:{previous_month_start:%Y-%m}",
            "Espelho mensal aguardando conferência",
            f"{employee.full_name}: o espelho de {previous_month_start:%m/%Y} ainda não foi conferido pelo RH.",
            month_start, employee,
        )

    training_employees = Employee.objects.filter(company=company, is_active=True).select_related("department")
    training_requirements = EmployeeTrainingRequirement.objects.filter(
        company=company, is_active=True,
    ).select_related("department")
    completed_trainings = list(EmployeeTraining.objects.filter(
        company=company,
        status=EmployeeTraining.Status.COMPLETED,
        employee__company=company,
    ).select_related("employee").order_by("-end_date", "-start_date"))
    for employee in training_employees:
        for requirement in training_requirements:
            if requirement.department_id and requirement.department_id != employee.department_id:
                continue
            if requirement.job_title and requirement.job_title.strip().casefold() != employee.job_title.strip().casefold():
                continue
            matches = [
                item for item in completed_trainings
                if item.employee_id == employee.id
                and item.course_name.strip().casefold() == requirement.course_name.strip().casefold()
            ]
            latest = matches[0] if matches else None
            completed_on = (latest.end_date or latest.start_date) if latest else None
            due_date = add_months_to_date(completed_on, requirement.validity_months) if completed_on and requirement.validity_months else None
            if not latest:
                title = "Treinamento obrigatório pendente"
                message = f"{employee.full_name}: o treinamento {requirement.course_name} ainda não possui conclusão registrada."
            elif due_date and due_date < today:
                title = "Treinamento obrigatório vencido"
                message = f"{employee.full_name}: o treinamento {requirement.course_name} venceu em {due_date:%d/%m/%Y}."
            elif due_date and (due_date - today).days <= requirement.due_soon_days:
                title = "Treinamento próximo do vencimento"
                message = f"{employee.full_name}: o treinamento {requirement.course_name} vence em {due_date:%d/%m/%Y}."
            else:
                continue
            sync_hr_notification(
                company, "training_compliance",
                f"training-requirement:{requirement.id}:employee:{employee.id}",
                title, message, due_date, employee,
            )

    return HRNotification.objects.filter(company=company, is_active=True).count()
