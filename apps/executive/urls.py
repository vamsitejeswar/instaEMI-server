from django.urls import path
from apps.executive.views.executive_views import (
    ExecutivePersonalInfoListCreateAPIView,
    ExecutivePersonalInfoRetrieveUpdateDestroyAPIView,
    ExecutiveEnteriesListCreateAPIView,
    ExecutiveEnteriesRetrieveUpdateDestroyAPIView
)

urlpatterns = [
    path('executive-personal-infos/', ExecutivePersonalInfoListCreateAPIView.as_view(), name='executive-personal-info-list-create'),
    path('executive-personal-infos/<str:executive_id>/', ExecutivePersonalInfoRetrieveUpdateDestroyAPIView.as_view(), name='executive-personal-info-detail'),

    # from common apis urls
    path('executives/', ExecutiveEnteriesListCreateAPIView.as_view(), name='executive-list-create'),
    path('executives/<uuid:executive_application_id>/', ExecutiveEnteriesRetrieveUpdateDestroyAPIView.as_view(), name='executive-detail'),
]
