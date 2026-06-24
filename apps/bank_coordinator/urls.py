from django.urls import path
from apps.bank_coordinator.views.bank_coordinator_view import (
    BankCoordinatorPersonalInfoRetrieveUpdateDestroyAPIView,

    BankCoordinatorPersonalInfoListCreateAPIView,
    BankCoordinatorDashboardCountView,
)

urlpatterns = [

    path('coordinators/', BankCoordinatorPersonalInfoListCreateAPIView.as_view(), name='coordinator-list-create'),
    path('coordinators/<str:coordinator_id>/', BankCoordinatorPersonalInfoRetrieveUpdateDestroyAPIView.as_view(), name='coordinator-detail'),
    path('dashboard/<str:coordinator_id>/', BankCoordinatorDashboardCountView.as_view(), name='coordinator-dashboard'),
]