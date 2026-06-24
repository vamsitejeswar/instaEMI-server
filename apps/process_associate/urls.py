from django.urls import path
from apps.process_associate.views.process_associate_view import ProcessAssociatePersonalInfoListCreateAPIView,ProcessAssociatePersonalInfoRetrieveUpdateDestroyAPIView,ProcessAssociateDashboardCountView


urlpatterns = [


    path('associate-personal-infos/', ProcessAssociatePersonalInfoListCreateAPIView.as_view(), name='associate-personal-info-list-create'),
    path('associate-personal-infos/<str:associate_id>/', ProcessAssociatePersonalInfoRetrieveUpdateDestroyAPIView.as_view(), name='associate-personal-info-detail'),

    path('associatedashboard/', ProcessAssociateDashboardCountView.as_view(), name='associatedashboard'),

]