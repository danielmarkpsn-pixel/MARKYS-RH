from django.contrib import admin
from django.urls import path,include
from rest_framework_simplejwt.views import TokenRefreshView
from apps.core.views import health,CompanyRegistrationView,ThrottledTokenObtainPairView
urlpatterns=[
 path("admin/",admin.site.urls),
 path("api/health/",health),
 path("api/auth/register-company/",CompanyRegistrationView.as_view()),
 path("api/auth/token/",ThrottledTokenObtainPairView.as_view()),
 path("api/auth/token/refresh/",TokenRefreshView.as_view()),
 path("api/",include("apps.core.urls")),
]
