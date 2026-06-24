from django.urls import path
from apps.national_sales_manager.views.national_sales_manager_views import (
    SalesManagerPersonalInfoRetrieveUpdateDestroyAPIView,SalesManagerDashboardCountView,NationalManagerEmployeesAPIView
)
urlpatterns = [
    
    path('sales-manager-personal-info/<str:sales_manager_id>/', SalesManagerPersonalInfoRetrieveUpdateDestroyAPIView.as_view(), name='sales-manager-personal-info'),
    
    path('sales-manager-dashboard/', SalesManagerDashboardCountView.as_view(), name='sales-manager-dashboard-count'),
        path(
        'national-sales-managers-reporting-employess/<str:national_manager_id>/employees/',
        NationalManagerEmployeesAPIView.as_view(),
        name='national-manager-employees'
    ),
]