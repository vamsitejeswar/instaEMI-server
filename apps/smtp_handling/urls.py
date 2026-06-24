from django.urls import path
from apps.smtp_handling.views.smtp_handling_views import WelcomeEmailListCreateAPIView


urlpatterns = [
    path('customer-welcome-mail-logs/',WelcomeEmailListCreateAPIView.as_view(),name = "welcome-email-logs-list-create-api")
]
