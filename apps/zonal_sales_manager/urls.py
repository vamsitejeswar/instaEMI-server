from django.urls import path
from apps.zonal_sales_manager.views.zonal_sales_view import (
    ZonalSalesManagerPersonalInfoRetrieveUpdateDestroyAPIView,ZonalManagerEmployeesAPIView
)
urlpatterns = [
    path(
        'zonal-sales-manager-personal-info/<str:zonal_sales_manager_id>/', 
        ZonalSalesManagerPersonalInfoRetrieveUpdateDestroyAPIView.as_view(),
        name='zonal-sales-manager-personal-info'
    ),
    path(
    'zonal-sales-managers-reporting-employees/<str:zonal_manager_id>/employees/',
    ZonalManagerEmployeesAPIView.as_view(),
    name='zonal-manager-employees'
),

]
