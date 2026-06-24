from rest_framework_simplejwt.views import TokenRefreshView
from django.urls import path, include


urlpatterns = [
    path('api/auth/', include('apps.authentication.urls')),
    path("api/admins/", include("apps.admins.urls")),
    path("api/customer/", include("apps.customer.urls")),
    path('api/common_apis/',include("apps.common_apis.urls")),
    path("api/process_associate/", include("apps.process_associate.urls")),
    path("api/bank_coordinator/", include("apps.bank_coordinator.urls")),
    path("api/loan_advisor/", include("apps.loan_advisor.urls")),
    path("api/executive/", include("apps.executive.urls")),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path("api/national_sales_manager/", include("apps.national_sales_manager.urls")),
    path("api/credit_manager/", include("apps.credit_manager.urls")),
    path("api/regional_manager/", include("apps.regional_sales_manager.urls")),
    path("api/zonal_manager/", include('apps.zonal_sales_manager.urls')),
    path("api/cibil_integration/", include('apps.cibil_integration.urls')),
    path("api/smtp_handling/", include('apps.smtp_handling.urls')),
    path("api/document_processing/", include('apps.document_processing.urls')),
]

