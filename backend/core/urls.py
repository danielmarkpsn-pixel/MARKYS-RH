from django.urls import path
from .views import company_context, health

urlpatterns = [
    path('health/', health, name='health'),
    path('company/context/', company_context, name='company-context'),
]
