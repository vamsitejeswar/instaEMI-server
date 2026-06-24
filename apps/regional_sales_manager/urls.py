from django.urls import path

from apps.regional_sales_manager.views.regional_manager_view import RegionalSalesManagerPersonalInfoListCreateAPIView, RegionalSalesManagerPersonalInfoRetrieveUpdateDestroyAPIView,RegionalManagerEmployeesAPIView

urlpatterns = [
    path('personal-info/',RegionalSalesManagerPersonalInfoListCreateAPIView.as_view(),name='regional-sales-manager-list-create'),
    path('personal-info/<str:regional_sales_manager_id>/',RegionalSalesManagerPersonalInfoRetrieveUpdateDestroyAPIView.as_view(),name='regional-sales-manager-restroy-update-delete'),
    path(
        'employees-list/<str:regional_manager_id>/employees/',
        RegionalManagerEmployeesAPIView.as_view(),
        name='regional-manager-employees'
    ),
]
