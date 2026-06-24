from django.urls import path
from apps.loan_advisor.views.loan_advisor_views import (
    LoanAdvisorPersonalInfoListCreateAPIView, 
    LoanAdvisorPersonalInfoRetrieveUpdateDestroyAPIView,
    LoanAdvisorDashboardCountView,
    


    )

urlpatterns = [
    path('loan-advisor-personal-infos/', LoanAdvisorPersonalInfoListCreateAPIView.as_view(), name='loan-advisor-personal-info-list-create'),
    path('loan-advisor-personal-infos/<str:loan_advisor_id>/', LoanAdvisorPersonalInfoRetrieveUpdateDestroyAPIView.as_view(), name='loan-advisor-personal-info-detail'),
    path('dashboard/<str:loan_advisor_id>/', LoanAdvisorDashboardCountView.as_view(), name='loan-advisor-dashboard'),
    # path('customer-applications-withoutcustomerid/', LoanAdvisorCustomerApplicationswithoutcustomeridView.as_view(), name='customer-applications-withoutcustomerid'),
]
