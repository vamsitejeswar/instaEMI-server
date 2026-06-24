from django.urls import path

from apps.credit_manager.views.credit_manager_views import CreditManagerPersonalInfoListCreateAPIView, CreditManagerPersonalInfoRetrieveUpdateDestroyAPIView
urlpatterns=[
    path('personal-info/',CreditManagerPersonalInfoListCreateAPIView.as_view(),name='credit-manager-personal-info-list-create'),
    path('personal-info/<str:credit_manager_id>/',CreditManagerPersonalInfoRetrieveUpdateDestroyAPIView.as_view(),name='credit-manager-personal-info-retrieve-update-destroy')
]